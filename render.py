import os, re, textwrap, wave, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from moviepy import ImageClip, VideoFileClip, AudioFileClip, concatenate_videoclips, vfx
from piper_tts import PiperVoice

W, H, FPS = 1920, 1080, 24
WORK, OUT = Path('work'), Path('output')
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def stamp(sec):
    h, ms = divmod(round(sec * 1000), 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def chunks(text):
    words, part = text.split(), []
    for word in words:
        if part and len(' '.join(part + [word])) > 82:
            yield ' '.join(part)
            part = []
        part.append(word)
    if part:
        yield ' '.join(part)


def lines(text, draw, font, max_width):
    line = ''
    for word in text.split():
        joined = (line + ' ' + word).strip()
        if line and draw.textlength(joined, font=font) > max_width:
            yield line
            line = word
        else:
            line = joined
    if line:
        yield line


def visual(i, total, title, scene, duration):
    candidates = sorted(p for p in Path('assets').glob(f'{i:02}.*')
                        if not p.is_symlink() and p.suffix.lower() in {'.jpg','.jpeg','.png','.webp','.mp4','.mov'})
    file = WORK / f'card_{i}.png'
    if candidates:
        source = candidates[0]
        if source.suffix.lower() in {'.mp4','.mov'}:
            clip = VideoFileClip(str(source), audio=False)
            resized = clip.resized(max(W/clip.w, H/clip.h))
            edited = resized.cropped(x_center=resized.w/2, y_center=resized.h/2, width=W, height=H)
            if edited.size != (W,H):
                edited = edited.resized((W,H))
            if edited.duration < duration:
                edited = edited.with_effects([vfx.Loop(duration=duration)])
            else:
                edited = edited.subclipped(0, duration)
            return edited.with_duration(duration)
        with Image.open(source) as image:
            ImageOps.fit(ImageOps.exif_transpose(image).convert('RGB'), (W,H)).save(file)
    else:
        image = Image.new('RGB', (W,H), '#101c2c')
        draw = ImageDraw.Draw(image)
        for y in range(H):
            draw.line((0,y,W,y), fill=(15+y*12//H,30+y*24//H,49+y*30//H))
        draw.rounded_rectangle((100,110,1820,850), radius=42, fill='#192d43')
        draw.rectangle((144,156,154,470), fill='#61d6c6')
        small, heading, body = (ImageFont.truetype(FONT,30), ImageFont.truetype(BOLD,78), ImageFont.truetype(FONT,48))
        draw.text((180,160), f'ESCENA {i:02} / {total:02}', font=small, fill='#61d6c6')
        y = 238
        for line in list(lines(title,draw,heading,1500))[:3]:
            draw.text((180,y),line,font=heading,fill='white')
            y += 95
        y += 24
        for line in list(lines(scene,draw,body,1490))[:3]:
            draw.text((180,y),line,font=body,fill='#c7d9e8')
            y += 63
        image.save(file)
    return ImageClip(str(file)).with_duration(duration)


def main():
    title = os.getenv('TITULO','Tu primer vídeo').strip()
    script = os.getenv('GUION','Bienvenido. Este vídeo se ha creado de forma automática. | La narración y los subtítulos se han sincronizado en castellano.').strip()
    if not title or len(title)>100 or not script or len(script)>1600:
        raise ValueError('Título: 1–100 caracteres; guion: 1–1600 caracteres.')
    scenes = [s.strip() for s in re.split(r'\n\s*\n|\|',script) if s.strip()]
    if not scenes or len(scenes)>12:
        raise ValueError('Usa de 1 a 12 escenas.')
    WORK.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    voice = PiperVoice.load('es_ES-davefx-medium.onnx')
    elapsed, entries, clips, audios = 0.0, [], [], []
    try:
        for i, scene in enumerate(scenes,1):
            spec, raw = None, []
            for j, phrase in enumerate(chunks(scene),1):
                path = WORK / f'cue_{i}_{j}.wav'
                with wave.open(str(path),'wb') as f:
                    voice.synthesize_wav(phrase,f)
                with wave.open(str(path),'rb') as f:
                    fmt = (f.getnchannels(),f.getsampwidth(),f.getframerate())
                    if spec is not None and fmt != spec:
                        raise ValueError('Audio inconsistente')
                    spec = fmt
                    n = f.getnframes()
                    data = f.readframes(n)
                duration = n/spec[2]
                if duration <= 0:
                    raise ValueError('Audio vacío')
                pause = int(spec[2]*.12)
                raw += [data,bytes(pause*spec[0]*spec[1])]
                caption = '\n'.join(textwrap.wrap(phrase,width=42))
                entries.append(f'{len(entries)+1}\n{stamp(elapsed)} --> {stamp(elapsed+duration)}\n{caption}\n')
                elapsed += duration+pause/spec[2]
                if elapsed>120:
                    raise ValueError('El guion supera los 120 segundos; acórtalo.')
            audio_path = WORK/f'scene_{i}.wav'
            with wave.open(str(audio_path),'wb') as f:
                f.setnchannels(spec[0]); f.setsampwidth(spec[1]); f.setframerate(spec[2]); f.writeframes(b''.join(raw))
            audio = AudioFileClip(str(audio_path))
            audios.append(audio)
            clips.append(visual(i,len(scenes),title,scene,audio.duration).with_audio(audio))
        (OUT/'subtitulos.srt').write_text('\n'.join(entries),encoding='utf-8')
        montage = concatenate_videoclips(clips,method='chain')
        try:
            montage.write_videofile(str(WORK/'montaje.mp4'),fps=FPS,codec='libx264',audio_codec='aac',preset='ultrafast',threads=2,ffmpeg_params=['-pix_fmt','yuv420p'])
        finally:
            montage.close()
        style = 'FontName=DejaVu Sans,FontSize=17,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=1,Shadow=0,Alignment=2,MarginV=28'
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(WORK/'montaje.mp4'),'-vf',f"subtitles=output/subtitulos.srt:force_style='{style}'",'-c:v','libx264','-preset','veryfast','-b:v','2300k','-maxrate','2600k','-bufsize','5200k','-threads','2','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',str(OUT/'video.mp4')],check=True)
        if sum(p.stat().st_size for p in OUT.iterdir() if p.is_file())>45_000_000:
            raise ValueError('Resultado superior a 45 MB.')
        print(f'Vídeo listo: {elapsed:.1f} segundos')
    finally:
        for clip in clips+audios:
            clip.close()


if __name__ == '__main__':
    main()
