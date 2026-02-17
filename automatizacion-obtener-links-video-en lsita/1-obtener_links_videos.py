import asyncio
import json
from datetime import datetime
from yt_dlp import YoutubeDL

# Configuración de concurrencia (Ajusta según tu conexión)
MAX_CONCURRENT_REQUESTS = 30 

async def get_video_metadata(video_url, semaphore):
    """Extrae metadatos de un video de forma asíncrona y segura."""
    async with semaphore:
        # Ejecutamos yt-dlp en un hilo para no bloquear el loop de asyncio
        loop = asyncio.get_event_loop()
        
        def extract():
            ydl_opts = {
                "quiet": True,
                "no_warnings": True,
                "skip_download": True,
                "extract_flat": False, # Necesario para metadatos completos
            }
            with YoutubeDL(ydl_opts) as ydl:
                return ydl.extract_info(video_url, download=False)

        try:
            info = await loop.run_in_executor(None, extract)
            return {
                "video_id": info.get("id"),
                "title": info.get("title"),
                "url": video_url,
                "duration_sec": info.get("duration"),
                "view_count": info.get("view_count"),
                "like_count": info.get("like_count"),
                "upload_date": info.get("upload_date"),
                "description": info.get("description")[:500] if info.get("description") else None, # Recortado para ahorrar espacio
                "tags": info.get("tags"),
                "status": "success"
            }
        except Exception as e:
            return {"url": video_url, "status": "error", "error": str(e)}

async def main():
    channel_url = "https://www.youtube.com/@FaridDieckOficial/videos"
    
    # 1. Obtener lista base de videos (Rápido)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Obteniendo lista del canal...")
    ydl_opts_flat = {"quiet": True, "extract_flat": "in_playlist", "skip_download": True}
    
    with YoutubeDL(ydl_opts_flat) as ydl:
        result = ydl.extract_info(channel_url, download=False)
        entries = result.get("entries", [])

    total = len(entries)
    print(f"Total videos detectados: {total}")

    # 2. Procesamiento concurrente con Semáforo
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    tasks = []
    
    for entry in entries:
        url = entry.get("url") or f"https://www.youtube.com/watch?v={entry.get('id')}"
        tasks.append(get_video_metadata(url, semaphore))

    print(f"[{datetime.now().strftime('%H:%M:%S')}] Extrayendo metadatos detallados...")
    
    results = []
    count = 0
    # Usamos as_completed para ver progreso en tiempo real
    for response in asyncio.as_completed(tasks):
        res = await response
        results.append(res)
        count += 1
        if count % 10 == 0 or count == total:
            print(f"Procesados: {count}/{total} ({(count/total)*100:.1f}%)", end="\r")

    # 3. Guardar resultados
    final_data = {
        "channel": channel_url,
        "updated_at": datetime.now().isoformat(),
        "total": len(results),
        "videos": results
    }

    filename = "farid_dieck_optimized.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(final_data, f, ensure_ascii=False, indent=2)

    print(f"\n\n✔ Proceso finalizado. Archivo '{filename}' creado.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass