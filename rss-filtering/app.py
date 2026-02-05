from flask import Flask, Response, abort
import feedparser
from feedgen.feed import FeedGenerator
import yaml
import os

app = Flask(__name__)

CONFIG_PATH = '/app/config/config.yml'

def load_config():
    with open(CONFIG_PATH, 'r') as file:
        return yaml.safe_load(file)

def check_filters(text, include_list, exclude_list):
    text = text.lower()
    
    # 1. Lógica de EXCLUSIÓN (Prioritaria)
    # Si hay palabras en exclude y alguna aparece en el texto -> BLOQUEAR
    if exclude_list:
        if any(bad_word.lower() in text for bad_word in exclude_list):
            return False

    # 2. Lógica de INCLUSIÓN
    # Si la lista include está vacía -> APROBAR (Comportamiento "Todo")
    if not include_list:
        return True
    
    # Si hay palabras en include, al menos una debe aparecer -> APROBAR
    if any(good_word.lower() in text for good_word in include_list):
        return True
        
    # Si hay lista de inclusión pero no se encontró ninguna coincidencia -> BLOQUEAR
    return False

@app.route('/<feed_id>')
def get_feed(feed_id):
    config = load_config()
    
    # Buscar la configuración para el ID solicitado (ej: "vandal")
    feed_config = next((item for item in config['feeds'] if item['id'] == feed_id), None)
    
    if not feed_config:
        return abort(404, description="Feed ID no encontrado en config.yml")

    # Obtener datos
    target_url = feed_config['url']
    includes = feed_config.get('include', [])
    excludes = feed_config.get('exclude', [])

    # Procesar RSS
    original_feed = feedparser.parse(target_url)
    fg = FeedGenerator()
    fg.title(f'[F] {original_feed.feed.get("title", feed_id)}')
    fg.link(href=original_feed.feed.get('link', target_url), rel='alternate')
    fg.description(f'Feed filtrado para {feed_id}')

    for entry in original_feed.entries:
        title = entry.get('title', '')
        summary = entry.get('summary', '')
        content_block = f"{title} {summary}"

        if check_filters(content_block, includes, excludes):
            fe = fg.add_entry()
            fe.title(title)
            fe.link(href=entry.link)
            fe.description(summary)
            # Mantener ID original para evitar duplicados en el bot
            fe.id(entry.get('id', entry.link))

    return Response(fg.rss_str(pretty=True), mimetype='application/rss+xml')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)