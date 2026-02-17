import os
import sys
from moviepy import VideoFileClip
from groq import Groq
import math
from datetime import timedelta

def format_timestamp(seconds):
    """Convierte segundos en formato H:MM:SS o MM:SS."""
    return str(timedelta(seconds=int(seconds)))

def extraer_audio(video_path, audio_path):
    """Extrae el audio de un archivo de video."""
    print(f"--- Extrayendo audio de: {video_path} ---")
    video = VideoFileClip(video_path)
    video.audio.write_audiofile(audio_path)
    video.close()
    print(f"--- Audio extraído: {audio_path} ---")

def transcribir_audio(audio_path, api_key):
    """Envia el audio a Groq para transcripción con segmentos."""
    print("--- Transcribiendo audio con Groq API ---")
    client = Groq(api_key=api_key)
    
    with open(audio_path, "rb") as file:
        transcription = client.audio.transcriptions.create(
            file=(audio_path, file.read()),
            model="whisper-large-v3",
            response_format="verbose_json",
        )
    return transcription

def procesar_segmentos(transcription):
    """Agrupa la transcripción por segmentos de 1 minuto."""
    segments = transcription.segments
    grouped_text = {} # min -> text
    
    for segment in segments:
        # Manejar si el segmento es un objeto o diccionario (basado en experiencia previa)
        if isinstance(segment, dict):
            start = segment.get('start', 0)
            text = segment.get('text', '')
        else:
            start = getattr(segment, 'start', 0)
            text = getattr(segment, 'text', '')
            
        minute = int(start // 60)
        if minute not in grouped_text:
            grouped_text[minute] = []
        grouped_text[minute].append(text.strip())
    
    return grouped_text

def generar_markdown(grouped_text, output_path, video_filename):
    """Genera el archivo .md documentado."""
    print(f"--- Generando archivo Markdown: {output_path} ---")
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# Transcripción Documentada: {video_filename}\n\n")
        f.write(f"> **Archivo original:** {video_filename}\n\n")
        
        minutes = sorted(grouped_text.keys())
        for min_idx in minutes:
            start_time = f"{min_idx}:00"
            end_time = f"{min_idx + 1}:00"
            f.write(f"## 🕒 {start_time} – {end_time}\n\n")
            f.write(" ".join(grouped_text[min_idx]) + "\n\n")
            
    print("--- Archivo Markdown generado exitosamente ---")

def main():
    # Configuración (Se puede ajustar para recibir argumentos o usar variables de entorno)
    api_key = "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"

    # Buscar el primer video en el directorio actual si no se proporciona uno
    videos_ext = ('.mp4', '.mkv', '.avi', '.mov')
    video_files = [f for f in os.listdir('.') if f.lower().endswith(videos_ext)]
    
    if not video_files:
        print("No se encontraron archivos de video en el directorio.")
        return

    video_input = video_files[0]
    audio_output = "temp_audio.mp3"
    markdown_output = f"{os.path.splitext(video_input)[0]}_transcripcion.md"

    try:
        extraer_audio(video_input, audio_output)
        transcription = transcribir_audio(audio_output, api_key)
        grouped_text = procesar_segmentos(transcription)
        generar_markdown(grouped_text, markdown_output, video_input)
    except Exception as e:
        print(f"Ocurrió un error: {e}")
    finally:
        if os.path.exists(audio_output):
            os.remove(audio_output)
            print("--- Archivo temporal de audio eliminado ---")

if __name__ == "__main__":
    main()
