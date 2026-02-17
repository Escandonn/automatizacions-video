import os
import subprocess
import json
from groq import Groq

# ==========================
# CONFIGURACIÓN
# ==========================

VIDEO_PATH = "video.mp4"
MODEL = "whisper-large-v3"  # o whisper-large-v3-turbo
LANGUAGE = "es"
QUEMAR_SUBTITULOS = True

# ==========================
# UTILIDADES
# ==========================

def convertir_audio(video):
    salida = "audio_procesado.flac"
    comando = [
        "ffmpeg",
        "-y",
        "-i", video,
        "-ar", "16000",
        "-ac", "1",
        "-map", "0:a",
        "-c:a", "flac",
        salida
    ]
    subprocess.run(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return salida


def formato_srt(segundos):
    horas = int(segundos // 3600)
    minutos = int((segundos % 3600) // 60)
    seg = int(segundos % 60)
    ms = int((segundos - int(segundos)) * 1000)
    return f"{horas:02}:{minutos:02}:{seg:02},{ms:03}"


def generar_srt(transcription):
    srt_file = "subtitulos.srt"

    # La API de Groq puede devolver un objeto con atributo 'segments' 
    # o un diccionario. Manejamos ambos casos.
    if hasattr(transcription, 'segments'):
        segments = transcription.segments
    elif isinstance(transcription, dict):
        segments = transcription.get('segments', [])
    else:
        # Fallback por si la estructura es diferente a la esperada
        try:
            segments = transcription.segments
        except AttributeError:
            segments = []

    with open(srt_file, "w", encoding="utf-8") as f:
        for i, segment in enumerate(segments, start=1):
            # Manejamos el segmento como diccionario o como objeto
            if isinstance(segment, dict):
                inicio_seg = segment.get('start', 0)
                fin_seg = segment.get('end', 0)
                texto = segment.get('text', '').strip()
            else:
                inicio_seg = getattr(segment, 'start', 0)
                fin_seg = getattr(segment, 'end', 0)
                texto = getattr(segment, 'text', '').strip()

            inicio = formato_srt(inicio_seg)
            fin = formato_srt(fin_seg)

            f.write(f"{i}\n")
            f.write(f"{inicio} --> {fin}\n")
            f.write(f"{texto}\n\n")

    return srt_file


def incrustar_subtitulos(video, srt):
    salida = "video_con_subtitulos.mp4"
    comando = [
        "ffmpeg",
        "-y",
        "-i", video,
        "-vf", f"subtitles={srt}",
        salida
    ]
    subprocess.run(comando)
    return salida


# ==========================
# EJECUCIÓN
# ==========================

if __name__ == "__main__":

    if not os.path.exists(VIDEO_PATH):
        print("❌ El video no existe.")
        exit()

    print("🎧 Convirtiendo audio...")
    audio = convertir_audio(VIDEO_PATH)

    print("🚀 Enviando a Groq...")
    client = Groq(api_key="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")

    with open(audio, "rb") as file:
        transcription = client.audio.transcriptions.create(
            file=file,
            model=MODEL,
            language=LANGUAGE,
            response_format="verbose_json",
            timestamp_granularities=["segment"],
            temperature=0.0
        )

    print("📝 Generando SRT...")
    srt_path = generar_srt(transcription)

    print(f"✅ Subtítulos creados: {srt_path}")

    if QUEMAR_SUBTITULOS:
        print("🎬 Incrustando subtítulos...")
        salida = incrustar_subtitulos(VIDEO_PATH, srt_path)
        print(f"🎉 Video final: {salida}")

    print("🏁 Proceso terminado.")