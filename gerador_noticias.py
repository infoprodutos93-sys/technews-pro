import os
import sys
import re
import io
import html
import math
import wave
import struct
import random
import json
import textwrap
import urllib.parse
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

# Fuso Horário Oficial de Brasília (BRT / UTC-3)
FUSO_BRASIL = timezone(timedelta(hours=-3))

# Importações seguras + Patch de compatibilidade Pillow 10+ com MoviePy 1.x
try:
    from PIL import Image, ImageDraw, ImageFont, ImageEnhance
    if not hasattr(Image, "ANTIALIAS"):
        Image.ANTIALIAS = getattr(Image, "Resampling", Image).LANCZOS
    PIL_DISPONIVEL = True
except ImportError:
    PIL_DISPONIVEL = False

try:
    from moviepy.editor import ImageClip, AudioFileClip
    MOVIEPY_DISPONIVEL = True
except ImportError:
    MOVIEPY_DISPONIVEL = False

# ==============================================================================
# CONFIGURAÇÃO DE CHAVES E SEGURANÇA (GITHUB SECRETS)
# ==============================================================================
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "4e42db8a8a6645fbad1039ba84a6ea4f")
NEWSDATA_API_KEY = os.getenv("NEWSDATA_API_KEY", "")
API_FUTEBOL_KEY = os.getenv("API_FUTEBOL_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN", "")
META_PAGE_ID = os.getenv("META_PAGE_ID", "")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
ONESIGNAL_APP_ID = os.getenv("ONESIGNAL_APP_ID", "")
ONESIGNAL_REST_KEY = os.getenv("ONESIGNAL_REST_KEY", "")

ARQUIVO_MEMORIA_META = ".ultimo_post_meta.txt"
ARQUIVO_FILA_POST = ".fila_post_meta.json"
ARQUIVO_GOOGLE_VERIF = "google28d5384ab7e71bf6.html"
CAMINHO_API_JSON = "api/v1/noticias.json"

# ==============================================================================
# LINKS OFICIAIS DE MONETIZAÇÃO E FUNIL (V10.4)
# ==============================================================================
URL_PORTAL_OFICIAL = "https://infoprodutos93-sys.github.io/technews-pro/"
URL_PAGINA_FACEBOOK = "https://www.facebook.com/profile.php?id=61595764085996"
GA4_ID = os.getenv("GA4_ID", "G-8YDK4EHG6F")  # TechNews PRO, criado 2026-12-12

def barra_seguir_html():
    """Loop blog -> pagina: barra fixa em todas as paginas geradas."""
    fb = URL_PAGINA_FACEBOOK + "&utm_source=blog&utm_medium=follow_bar&utm_campaign=technews_loop"
    zap = "https://api.whatsapp.com/send?text=" + urllib.parse.quote(
        "TechNews PRO | notícias em tempo real " + URL_PORTAL_OFICIAL + "?utm_source=whatsapp&utm_medium=share")
    return (
        '<div id="tn-follow-bar" style="position:sticky;top:0;z-index:9999;display:flex;gap:.7rem;'
        'align-items:center;justify-content:center;flex-wrap:wrap;padding:.65rem 1rem;'
        'background:linear-gradient(90deg,#b91c1c,#111827);color:#fff;font-weight:800;font-size:.92rem;text-align:center">'
        '<span id="tn-follow-text">🚨 As notícias que bombam na página, completas aqui no blog</span>'
        f'<a href="{fb}" target="_blank" rel="noopener" style="background:#1877f2;color:#fff;padding:.5rem 1rem;border-radius:999px;text-decoration:none;font-weight:900">▶ Seguir TechNews PRO no Facebook</a>'
        f'<a href="{zap}" target="_blank" rel="noopener" style="background:#25d366;color:#fff;padding:.5rem 1rem;border-radius:999px;text-decoration:none;font-weight:900">Compartilhar no WhatsApp</a>'
        '</div>'
        "<script>(function(){var q=new URLSearchParams(location.search);var t=document.getElementById('tn-follow-text');"
        "if(q.get('utm_source')==='facebook'&&t){t.textContent='👋 Você veio do reel da TechNews PRO — a matéria completa está abaixo. Segue a página para não perder a próxima:';}})();</script>"
    )

ADSENSE_CLIENT = "ca-pub-5803100034055611"  # conta existente, reativada 2026-12-12

def ga4_html():
    adsense = (f'<meta name="google-adsense-account" content="{ADSENSE_CLIENT}">'
               f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>')
    if not GA4_ID:
        return adsense
    return adsense + (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA4_ID}"></script>'
            f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}"
            f"gtag('js',new Date());gtag('config','{GA4_ID}');</script>")

SMARTLINK_ADSTERRA = "https://asiafilm.org/4/78ed9deb10feac05c15347b414e171ab"
SYSTEME_OPTIN_URL = "https://devanildobeeny146.systeme.io/3ed9605c"

# 1. Desenvolvimento Pessoal & Super Profissional IA (Botão Área VIP Global, Back-Redirect, FAQ 3, Quiz 1)
LINK_KIWIFY_1 = "https://pay.kiwify.com.br/TO0iLa6"
# 2. LUMI - Ofertas com Inteligência (Widget Lateral PRO, Cards Nativos Feed, FAQ 1, Quiz 2)
LINK_KIWIFY_2 = "https://pay.kiwify.com.br/BZcBEAI?afid=WXidNwGv"
# 3. Posts Virais © & Estratégia Digital (Exit-Intent Modal, Modal Resumo IA, FAQ 2, Quiz 3)
LINK_KIWIFY_3 = "https://pay.kiwify.com.br/jKot3Dn?afid=VDZB2ind"

IMAGENS_FALLBACK_CATEGORIA = {
    "⚽ Esportes": "https://images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=1200&q=85",
    "🏛️ Política": "https://images.unsplash.com/photo-1541872703-74c5e44368f9?auto=format&fit=crop&w=1200&q=85",
    "⭐ Famosos": "https://images.unsplash.com/photo-1514525253161-7a46d19cd819?auto=format&fit=crop&w=1200&q=85",
    "Finanças": "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&w=1200&q=85",
    "Ciência": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1200&q=85",
    "Tecnologia": "https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=85"
}

# ==============================================================================
# ROUTER INTELIGENTE POR CATEGORIA (FIM DO LINK GENÉRICO NAS REDES SOCIAIS)
# ==============================================================================
def obter_url_hub_por_categoria(categoria):
    c = (categoria or "").lower()
    if "esporte" in c or "futebol" in c:
        return f"{URL_PORTAL_OFICIAL}futebol.html?utm_source=facebook&utm_medium=reel&utm_campaign=esportes"
    elif "política" in c or "politica" in c:
        return f"{URL_PORTAL_OFICIAL}politica.html?utm_source=facebook&utm_medium=reel&utm_campaign=politica"
    elif "famosos" in c:
        return f"{URL_PORTAL_OFICIAL}famosos.html?utm_source=facebook&utm_medium=reel&utm_campaign=famosos"
    elif "finanças" in c or "financas" in c or "mercado" in c:
        return f"{URL_PORTAL_OFICIAL}cotacao-agora.html?utm_source=facebook&utm_medium=reel&utm_campaign=financas"
    return f"{URL_PORTAL_OFICIAL}inteligencia-artificial.html?utm_source=facebook&utm_medium=reel&utm_campaign=tecnologia"

# ==============================================================================
# GERADOR DINÂMICO DE FAQ (MÁQUINA DE VENDAS <DETAILS> + JSON-LD RICH SNIPPETS)
# ==============================================================================
def gerar_perguntas_faq_dinamicas(todas_noticias, dados_cot):
    usd_val = dados_cot["USDBRL"]["val"]
    btc_val = dados_cot["BTCBRL"]["val"]
    faqs_padrao = [
        {
            "pergunta": "1. Como usar a Inteligência Artificial para criar ofertas lucrativas e vender todos os dias?",
            "resposta": (
                "A maior revolução da IA generativa não está apenas na criação de textos, mas na engenharia de ofertas de alta conversão. "
                "A ferramenta LUMI automatiza esse processo de descoberta de nicho e estruturação de copy, permitindo que você lance produtos validados em dias, não meses."
            ),
            "cta_texto": "🚀 Acessar LUMI Agora",
            "cta_link": LINK_KIWIFY_2,
            "cta_estilo": "display:inline-block; margin-top:1rem; padding:0.8rem 1.5rem; background:var(--neon); color:#000; text-decoration:none; font-weight:bold; border-radius:8px;"
        },
        {
            "pergunta": "2. Qual a melhor estratégia de investimento e tráfego para proteger patrimônio com IA e Ativos Digitais?",
            "resposta": (
                f"Com o Dólar comercial operando a {usd_val} e o Bitcoin em {btc_val}, o mercado financeiro e digital está sendo reescrito por algoritmos preditivos. "
                "Para quem quer dominar a atenção nas redes e construir ativos digitais sólidos, é essencial entender os padrões virais e tendências macroeconômicas antes que se tornem mainstream. Nosso guia definitivo ensina exatamente isso."
            ),
            "cta_texto": "📊 Ver Estratégia & Método Oficial",
            "cta_link": LINK_KIWIFY_3,
            "cta_estilo": "display:inline-block; margin-top:1rem; padding:0.8rem 1.5rem; background:var(--card-bg); border:1px solid var(--neon); color:var(--neon); text-decoration:none; font-weight:bold; border-radius:8px;"
        },
        {
            "pergunta": "3. Como a IA está impactando o mercado de trabalho e quais habilidades ter em 2026?",
            "resposta": (
                "Profissões inteiras estão desaparecendo enquanto outras surgem. Saber usar ferramentas de IA e desenvolver blindagem mental não é mais diferencial, é obrigação. "
                "Descubra como se posicionar como um 'Super Profissional' capaz de gerar receita única com a produtividade de dez pessoas."
            ),
            "cta_texto": "💡 Garantir Minha Vaga",
            "cta_link": LINK_KIWIFY_1,
            "cta_estilo": "display:inline-block; margin-top:1rem; padding:0.8rem 1.5rem; background:var(--card-bg); border:1px solid var(--neon); color:var(--neon); text-decoration:none; font-weight:bold; border-radius:8px;"
        }
    ]

    if OPENAI_API_KEY and todas_noticias:
        try:
            manchetes_contexto = " | ".join([n.get("title", "") for n in todas_noticias[:4]])
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {OPENAI_API_KEY}"}
            prompt = (
                f"Manchetes de hoje: {manchetes_contexto}. Dólar: {usd_val}, Bitcoin: {btc_val}.\n"
                "Gere um JSON com a chave 'faqs' contendo exatamente 3 objetos ('pergunta' e 'resposta') em Português do Brasil:\n"
                "- Item 1: Pergunta de alta busca no Google conectando IA e criação de ofertas digitais, finalizando a resposta explicando como a ferramenta LUMI automatiza a descoberta de nicho e estruturação de copy em dias.\n"
                "- Item 2: Pergunta sobre estratégia de patrimônio/tráfego com IA, câmbio e cripto, citando os dados do dia.\n"
                "- Item 3: Pergunta sobre como a IA impacta o mercado de trabalho em 2026 e como se tornar um Super Profissional de alta performance."
            )
            payload = {
                "model": "gpt-4o-mini",
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": "Você é um especialista em SEO (GEO) e copywriting de resposta direta. Responda apenas em JSON válido."},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": 420,
                "temperature": 0.6
            }
            r = requests.post(url, headers=headers, json=payload, timeout=10)
            if r.status_code == 200:
                geradas = json.loads(r.json()["choices"][0]["message"]["content"]).get("faqs", [])
                if len(geradas) == 3:
                    for idx in range(3):
                        if geradas[idx].get("pergunta") and geradas[idx].get("resposta"):
                            faqs_padrao[idx]["pergunta"] = f"{idx + 1}. " + re.sub(r'^\d+\.\s*', '', geradas[idx]["pergunta"].strip())
                            faqs_padrao[idx]["resposta"] = geradas[idx]["resposta"].strip()
        except Exception as e:
            print(f"Aviso geração FAQ IA: {e}")

    return faqs_padrao

def renderizar_bloco_faq_html(lista_faqs):
    itens_html = ""
    for i, item in enumerate(lista_faqs):
        attr_open = " open" if i == 0 else ""
        borda = "border-bottom: 1px solid var(--border);" if i < len(lista_faqs) - 1 else ""
        itens_html += f"""
        <details style="{borda} padding: 1rem 0; cursor: pointer;"{attr_open}>
            <summary style="font-weight: 800; font-size: 1.02rem; color: var(--neon);">
                {html.escape(item['pergunta'])}
            </summary>
            <p style="font-size: 0.9rem; color: var(--text-muted); margin-top: 0.7rem; line-height: 1.65;">
                {html.escape(item['resposta'])}
                <br>
                <a href="{item['cta_link']}" target="_blank" rel="noopener noreferrer" class="cta-button" style="{item['cta_estilo']}">{item['cta_texto']}</a>
            </p>
        </details>
        """
    return f"""
    <section class="faq-seo-section" style="margin-top: 3rem; background: var(--card-bg); border: 1px solid var(--border); border-radius: 16px; padding: 2rem;">
        <span class="badge-source" style="background: #3b82f6;">📚 Guias Executivos &amp; Perguntas Frequentes (GEO)</span>
        <h2 style="font-size: clamp(1.2rem, 3vw, 1.45rem); font-weight: 900; margin: 0.6rem 0 1.2rem 0;">
            Como a Inteligência Artificial está Transformando o Mercado Financeiro e os Negócios em 2026
        </h2>
        {itens_html}
    </section>
    """

# ==============================================================================
# TEMPLATE PRINCIPAL: INDEX.HTML (V10.4 - HOME FOCADA EM IA & MERCADO + FAQ)
# ==============================================================================
HTML_TEMPLATE_INDEX = """<!DOCTYPE html>
<html lang="pt-BR" data-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0">
    <meta name="referrer" content="no-referrer">
    <meta name="description" content="Terminal especializado em Inteligência Artificial, Mercado Financeiro, Cotações Ao Vivo, Automação e Ciência. Análises e dados em tempo real.">
    <meta name="robots" content="max-image-preview:large, index, follow">
    <link rel="canonical" href="{url_portal}">
    <link rel="alternate" type="application/rss+xml" title="TechNews PRO RSS Feed" href="{url_portal}feed.xml">

    <!-- OPEN GRAPH INSTITUCIONAL ÚNICO DA HOME -->
    <meta property="og:title" content="TechNews PRO | Terminal de Inteligência Artificial, Mercado & Inovação">
    <meta property="og:description" content="Acompanhe análises de Inteligência Artificial, cotações de Dólar e Bitcoin ao vivo, ferramentas generativas e tendências do mercado financeiro.">
    <meta property="og:image" content="{og_img}">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta property="og:url" content="{url_portal}">
    <meta property="og:type" content="website">
    <meta name="twitter:card" content="summary_large_image">

    <title>TechNews PRO | Terminal de Inteligência Artificial, Mercado & Inovação</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">

    <!-- GSAP CDN -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js" defer></script>

    <!-- SCHEMA JSON-LD (WEBSITES + NEWSARTICLE + FAQPAGE SINCRONIZADO) -->
    {schema_json_ld}

    <!-- ONESIGNAL PUSH -->
    <script src="https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.page.js" defer></script>
    <script>
      window.OneSignalDeferred = window.OneSignalDeferred || [];
      OneSignalDeferred.push(async function(OneSignal) {
        const appId = "{onesignal_id}";
        if (appId && appId.length > 10) {
          await OneSignal.init({ appId: appId, notifyButton: { enable: true } });
        }
      });
    </script>

    <style>
        :root[data-theme="dark"] {
            --bg-color: #070b14;
            --card-bg: rgba(17, 25, 40, 0.88);
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --primary: #ef4444;
            --accent: #3b82f6;
            --neon: #00f2fe;
            --dark-bar: #03060c;
            --border: rgba(255, 255, 255, 0.08);
            --glass: rgba(15, 23, 42, 0.88);
        }
        :root[data-theme="light"] {
            --bg-color: #f1f5f9;
            --card-bg: #ffffff;
            --text-main: #0f172a;
            --text-muted: #64748b;
            --primary: #ef4444;
            --accent: #2563eb;
            --neon: #0284c7;
            --dark-bar: #0f172a;
            --border: #e2e8f0;
            --glass: rgba(255, 255, 255, 0.94);
        }

        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Inter', sans-serif; transition: background-color 0.25s, color 0.2s; }
        html, body { width: 100%; max-width: 100vw; overflow-x: hidden; background-color: var(--bg-color); color: var(--text-main); line-height: 1.6; touch-action: manipulation; }
        #progress-bar { position: fixed; top: 0; left: 0; height: 3px; background: linear-gradient(90deg, var(--primary), var(--neon)); width: 0%; z-index: 99999; }

        .market-ticker { background: var(--dark-bar); color: #e2e8f0; padding: 0.5rem 4%; font-size: 0.78rem; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; font-family: 'JetBrains Mono', monospace; width: 100%; }
        .market-items { display: flex; gap: 1.2rem; align-items: center; overflow-x: auto; white-space: nowrap; max-width: 100%; -webkit-overflow-scrolling: touch; padding-bottom: 2px; }
        .market-items::-webkit-scrollbar { height: 3px; }
        .market-item { display: inline-flex; align-items: center; gap: 6px; }
        .up { color: #10b981; font-weight: 700; }
        .down { color: #ef4444; font-weight: 700; }
        .live-dot { width: 8px; height: 8px; background: #10b981; border-radius: 50%; display: inline-block; animation: blink 1.2s infinite; flex-shrink: 0; }
        @keyframes blink { 0%, 100% { opacity: 1; box-shadow: 0 0 8px #10b981; } 50% { opacity: 0.3; } }

        header { background: var(--glass); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px); padding: 0.9rem 4%; position: sticky; top: 0; z-index: 1000; border-bottom: 1px solid var(--border); width: 100%; }
        .nav-container { max-width: 1440px; margin: 0 auto; display: flex; justify-content: space-between; align-items: center; gap: 0.8rem; flex-wrap: wrap; }
        .logo { font-size: clamp(1.4rem, 4vw, 1.85rem); font-weight: 900; letter-spacing: -1px; color: var(--text-main); text-decoration: none; display: flex; align-items: center; gap: 6px; cursor: pointer; }
        .logo span { color: var(--primary); }
        .logo-badge { font-size: 0.62rem; background: rgba(239, 68, 68, 0.15); color: var(--primary); border: 1px solid var(--primary); padding: 2px 6px; border-radius: 4px; font-weight: 800; letter-spacing: 0.5px; }

        /* LIQUID GOOEY MENU LAYERED */
        .gooey-nav-wrapper { position: relative; display: flex; align-items: center; background: rgba(255,255,255,0.03); border-radius: 12px; border: 1px solid var(--border); padding: 6px; overflow-x: auto; max-width: 100%; -webkit-overflow-scrolling: touch; scroll-behavior: smooth; }
        .gooey-filter-layer { position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 1; filter: url('#gooey-effect'); }
        .gooey-blob { position: absolute; height: calc(100% - 12px); width: 80px; background: linear-gradient(135deg, var(--primary), #dc2626); border-radius: 9px; top: 6px; left: 6px; transition: transform 0.3s cubic-bezier(0.2, 0.8, 0.2, 1), width 0.3s cubic-bezier(0.2, 0.8, 0.2, 1); will-change: transform, width; box-shadow: 0 4px 14px rgba(239, 68, 68, 0.4); }
        .nav-links { display: flex; gap: 0.4rem; list-style: none; margin: 0; padding: 0; position: relative; z-index: 2; }
        .nav-links button, .nav-links a { background: transparent; border: none; color: var(--text-muted); font-weight: 700; font-size: 0.8rem; cursor: pointer; padding: 0.45rem 0.78rem; border-radius: 9px; text-decoration: none; flex-shrink: 0; transition: color 0.25s; white-space: nowrap; }
        .nav-links button:hover, .nav-links a:hover, .nav-links button.active, .nav-links a.active { color: #fff; }
        .nav-links a.hub-link { color: var(--neon); border: 1px solid rgba(0, 242, 254, 0.28); }

        .header-actions { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
        .search-box { position: relative; flex-grow: 1; }
        .search-box input { background: rgba(255,255,255,0.05); border: 1px solid var(--border); color: var(--text-main); padding: 0.48rem 0.9rem 0.48rem 2rem; border-radius: 8px; font-size: 0.84rem; width: 155px; outline: none; transition: 0.3s; }
        .search-box input:focus { width: 195px; border-color: var(--primary); }
        .search-icon { position: absolute; left: 9px; top: 50%; transform: translateY(-50%); font-size: 0.78rem; color: var(--text-muted); }

        .theme-btn { background: rgba(255,255,255,0.06); border: 1px solid var(--border); color: var(--text-main); padding: 0.45rem 0.75rem; border-radius: 8px; cursor: pointer; font-weight: 700; font-size: 0.82rem; display: flex; align-items: center; gap: 5px; }
        .cta-btn { background: linear-gradient(135deg, #ef4444, #b91c1c); color: #fff; border: none; padding: 0.5rem 1rem; border-radius: 8px; font-weight: 800; cursor: pointer; text-decoration: none; font-size: 0.82rem; box-shadow: 0 4px 15px rgba(239, 68, 68, 0.3); display: inline-flex; align-items: center; justify-content: center; gap: 6px; }

        .tags-bar { max-width: 1440px; margin: 1rem auto 0 auto; padding: 0 4%; display: flex; align-items: center; gap: 0.55rem; overflow-x: auto; white-space: nowrap; -webkit-overflow-scrolling: touch; }
        .tag-pill { background: var(--card-bg); border: 1px solid var(--border); color: var(--text-muted); padding: 4px 12px; border-radius: 20px; font-size: 0.76rem; font-weight: 600; cursor: pointer; transition: 0.2s; text-decoration: none; flex-shrink: 0; }
        .tag-pill:hover { border-color: var(--primary); color: var(--text-main); }

        .ad-banner-top { width: 100%; max-width: 970px; min-height: 90px; margin: 1.2rem auto; padding: 0 2%; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; overflow-x: auto; -webkit-overflow-scrolling: touch; }
        .main-container { max-width: 1440px; margin: 0 auto 4rem auto; padding: 0 4%; display: grid; grid-template-columns: 7.2fr 2.8fr; gap: 2.2rem; width: 100%; }
        .content-column, .sidebar { min-width: 0; max-width: 100%; }

        /* HERO CARROSSEL GSAP (COM DETECÇÃO DE SWIPE TOUCH) */
        .hero-card { position: relative; border-radius: 18px; overflow: hidden; box-shadow: 0 24px 48px rgba(0,0,0,0.45); margin-bottom: 2.2rem; display: flex; flex-direction: column; border: 1px solid var(--border); background: #070b14; touch-action: pan-y; user-select: none; }
        .hero-progress-wrap { position: absolute; top: 0; left: 0; right: 0; height: 4px; background: rgba(255,255,255,0.12); z-index: 20; }
        .hero-progress-bar { height: 100%; width: 0%; background: linear-gradient(90deg, var(--primary), var(--neon)); box-shadow: 0 0 12px var(--neon); }
        .hero-card img { width: 100%; height: 460px; object-fit: cover; opacity: 0.8; will-change: transform, opacity; }
        .hero-overlay { position: absolute; bottom: 0; left: 0; right: 0; background: linear-gradient(to top, rgba(3,6,12,0.98) 18%, rgba(3,6,12,0.75) 68%, transparent 100%); padding: 2.2rem; color: #fff; z-index: 10; }
        .hero-top-meta { display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 0.7rem; flex-wrap: wrap; }
        .badge-source { background: var(--primary); color: #fff; padding: 5px 12px; border-radius: 6px; font-size: 0.7rem; font-weight: 900; text-transform: uppercase; display: inline-block; }
        .hero-nav-controls { display: flex; align-items: center; gap: 8px; }
        .hero-nav-btn { background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.22); color: #fff; width: 34px; height: 34px; border-radius: 50%; cursor: pointer; font-weight: 900; display: inline-flex; align-items: center; justify-content: center; backdrop-filter: blur(6px); transition: 0.2s; }
        .hero-nav-btn:hover { background: var(--primary); border-color: var(--primary); transform: scale(1.08); }
        .hero-slide-dots { display: flex; gap: 6px; align-items: center; margin: 0 6px; }
        .hero-dot { width: 8px; height: 8px; border-radius: 50%; background: rgba(255,255,255,0.3); cursor: pointer; transition: 0.25s; }
        .hero-dot.active { width: 22px; border-radius: 10px; background: var(--neon); }
        .hero-overlay h1 { font-size: clamp(1.35rem, 3vw, 2.15rem); line-height: 1.25; margin-bottom: 0.75rem; font-weight: 900; }
        .hero-overlay p { color: #cbd5e1; font-size: clamp(0.88rem, 2vw, 1.02rem); margin-bottom: 1.1rem; }
        .hero-actions { display: flex; gap: 0.7rem; flex-wrap: wrap; }

        .section-title { font-size: clamp(1.1rem, 2.5vw, 1.35rem); font-weight: 900; margin-bottom: 1.4rem; border-left: 4px solid var(--primary); padding-left: 12px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
        .feed-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 1.5rem; width: 100%; }

        .news-card { background: var(--card-bg); border-radius: 14px; overflow: hidden; border: 1px solid var(--border); display: flex; flex-direction: column; transition: transform 0.25s ease; backdrop-filter: blur(10px); min-width: 0; }
        .news-card:hover { transform: translateY(-5px); border-color: rgba(239, 68, 68, 0.4); }
        .card-img-wrapper { position: relative; width: 100%; height: 195px; overflow: hidden; background: #1e293b; }
        .card-img-wrapper img { width: 100%; height: 100%; object-fit: cover; }
        .card-tag { position: absolute; top: 12px; left: 12px; background: rgba(3, 6, 12, 0.85); color: #fff; padding: 4px 10px; border-radius: 6px; font-size: 0.68rem; font-weight: 800; text-transform: uppercase; }
        .card-floating-btns { position: absolute; bottom: 10px; right: 10px; display: flex; gap: 6px; }
        .audio-btn { background: rgba(239, 68, 68, 0.92); color: #fff; border: none; padding: 5px 10px; border-radius: 20px; font-size: 0.72rem; font-weight: 700; cursor: pointer; }
        .zap-btn { background: rgba(16, 185, 129, 0.92); color: #fff; border: none; padding: 5px 9px; border-radius: 20px; font-size: 0.72rem; font-weight: 700; text-decoration: none; }

        .card-body { padding: 1.3rem; display: flex; flex-direction: column; flex-grow: 1; }
        .card-meta { font-size: 0.74rem; color: var(--text-muted); margin-bottom: 0.55rem; display: flex; justify-content: space-between; font-weight: 600; flex-wrap: wrap; gap: 4px; }
        .card-title { font-size: 1.08rem; font-weight: 800; color: var(--text-main); margin-bottom: 0.7rem; line-height: 1.35; word-wrap: break-word; }
        .card-desc { font-size: 0.86rem; color: var(--text-muted); margin-bottom: 1.2rem; flex-grow: 1; word-wrap: break-word; }
        .seo-internal-link { color: var(--neon); font-weight: 700; text-decoration: underline; }

        .card-footer-btns { display: grid; grid-template-columns: 1fr 1fr; gap: 0.55rem; margin-top: auto; }
        .btn-outline { background: rgba(255,255,255,0.05); color: var(--text-main); border: 1px solid var(--border); padding: 0.62rem; border-radius: 8px; font-weight: 700; font-size: 0.78rem; cursor: pointer; text-align: center; text-decoration: none; }
        .read-btn { background: var(--primary); color: #fff; font-weight: 700; font-size: 0.78rem; padding: 0.62rem; border-radius: 8px; text-decoration: none; text-align: center; }

        .native-ad-card { background: linear-gradient(145deg, rgba(239,68,68,0.14), rgba(15,23,42,0.92)); border: 2px solid rgba(239, 68, 68, 0.55); border-radius: 14px; padding: 1.6rem; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; }
        .native-ad-card .ad-badge { background: var(--primary); color: #fff; font-size: 0.68rem; font-weight: 900; padding: 3px 10px; border-radius: 20px; text-transform: uppercase; margin-bottom: 0.9rem; }

        /* MINI-QUIZ INTERATIVO */
        .quiz-card { background: linear-gradient(145deg, rgba(59,130,246,0.18), rgba(15,23,42,0.96)); border: 2px solid rgba(0, 242, 254, 0.45); border-radius: 14px; padding: 1.5rem; display: flex; flex-direction: column; justify-content: center; }
        .quiz-badge { background: linear-gradient(90deg, #3b82f6, #06b6d4); color: #fff; font-size: 0.68rem; font-weight: 900; padding: 4px 10px; border-radius: 20px; text-transform: uppercase; align-self: flex-start; margin-bottom: 0.75rem; }
        .quiz-btn { width: 100%; text-align: left; background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.14); color: var(--text-main); padding: 0.72rem 0.9rem; border-radius: 9px; font-size: 0.8rem; font-weight: 700; cursor: pointer; margin-top: 0.5rem; transition: 0.2s; display: flex; justify-content: space-between; align-items: center; }
        .quiz-btn:hover { background: var(--primary); color: #fff; border-color: var(--primary); transform: translateX(4px); }

        .sidebar { display: flex; flex-direction: column; gap: 1.8rem; }
        .widget { background: var(--card-bg); border-radius: 14px; padding: 1.35rem; border: 1px solid var(--border); width: 100%; overflow: hidden; }
        .widget-title { font-size: 1rem; font-weight: 900; margin-bottom: 1.1rem; padding-bottom: 0.55rem; border-bottom: 2px solid var(--primary); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; }
        .trending-list { list-style: none; display: flex; flex-direction: column; gap: 0.95rem; }
        .trending-item { display: flex; gap: 0.85rem; align-items: flex-start; text-decoration: none; color: inherit; cursor: pointer; }
        .trending-num { font-size: 1.3rem; font-weight: 900; color: var(--primary); font-family: 'JetBrains Mono', monospace; flex-shrink: 0; }
        .trending-text { font-size: 0.86rem; font-weight: 700; line-height: 1.35; }

        .table-responsive-wrapper { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
        .tabela-futebol { width: 100%; border-collapse: collapse; font-size: 0.78rem; font-family: 'JetBrains Mono', monospace; min-width: 240px; }
        .tabela-futebol th { text-align: left; padding: 6px 4px; border-bottom: 1px solid var(--border); color: var(--text-muted); font-size: 0.7rem; }
        .tabela-futebol td { padding: 7px 4px; border-bottom: 1px solid rgba(255,255,255,0.04); }
        .g4-badge { color: #10b981; font-weight: 800; }
        .z4-badge { color: #ef4444; font-weight: 800; }

        /* OPT-IN VIP LÚDICO SVG TRACKING */
        .newsletter-box { background: linear-gradient(135deg, #111827, #03060c); color: #fff; border-radius: 16px; padding: 1.6rem; text-align: center; border: 1px solid rgba(239, 68, 68, 0.4); position: relative; overflow: hidden; transition: border-color 0.3s, box-shadow 0.3s; }
        .newsletter-box.focused { border-color: var(--neon); box-shadow: 0 0 25px rgba(0, 242, 254, 0.25); }
        .optin-avatar-wrap { width: 64px; height: 64px; margin: 0 auto 0.65rem auto; position: relative; }
        .optin-svg { width: 100%; height: 100%; transition: transform 0.3s; }
        .newsletter-box.focused .optin-svg { transform: scale(1.1); }
        .optin-status { font-size: 0.72rem; font-family: 'JetBrains Mono', monospace; color: var(--neon); margin-bottom: 0.4rem; min-height: 18px; }
        .newsletter-box input { width: 100%; padding: 0.8rem; border-radius: 8px; border: 1px solid rgba(255,255,255,0.18); background: rgba(255,255,255,0.06); color: #fff; margin: 0.6rem 0; font-size: 0.86rem; outline: none; transition: 0.25s; position: relative; z-index: 2; }
        .newsletter-box input:focus { border-color: var(--neon); background: rgba(0, 242, 254, 0.06); }
        .newsletter-box button { width: 100%; padding: 0.84rem; background: linear-gradient(135deg, var(--primary), #b91c1c); color: #fff; border: none; border-radius: 8px; font-weight: 800; cursor: pointer; transition: transform 0.2s; position: relative; z-index: 2; }
        .newsletter-box button:hover { transform: translateY(-2px); }

        #reader-modal, #exit-modal, #adblock-modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(3, 6, 12, 0.9); z-index: 9999; justify-content: center; align-items: center; backdrop-filter: blur(8px); padding: 1rem; }
        .reader-box { background: var(--bg-color); border: 1px solid var(--border); width: 100%; max-width: 680px; border-radius: 16px; overflow: hidden; max-height: 90vh; display: flex; flex-direction: column; }
        .reader-img { width: 100%; height: 220px; object-fit: cover; }
        .reader-body { padding: 1.5rem; overflow-y: auto; }
        .reader-ai-box { background: rgba(59, 130, 246, 0.1); border-left: 4px solid var(--accent); padding: 0.95rem; border-radius: 6px; margin: 1rem 0; font-size: 0.9rem; }
        .reader-promo { background: rgba(239, 68, 68, 0.1); border: 1px dashed var(--primary); padding: 0.95rem; border-radius: 8px; text-align: center; margin-top: 1.2rem; }
        .adblock-content { background: var(--card-bg); color: var(--text-main); border: 1px solid rgba(239,68,68,0.45); width: 95%; max-width: 430px; border-radius: 20px; padding: 1.8rem 1.4rem; text-align: center; }
        .adblock-btn { background: var(--primary); color: #fff; padding: 0.85rem; border-radius: 8px; font-weight: 800; width: 100%; border: none; cursor: pointer; margin-top: 1.1rem; }
        .adblock-close { margin-top: 0.9rem; font-size: 0.78rem; color: var(--text-muted); text-decoration: underline; cursor: pointer; background: none; border: none; width: 100%; }

        #social-proof-toast { position: fixed; bottom: 16px; left: 16px; right: 16px; background: var(--card-bg); border: 1px solid var(--border); border-left: 4px solid #10b981; padding: 0.8rem 1rem; border-radius: 12px; z-index: 8000; display: flex; align-items: center; gap: 10px; font-size: 0.78rem; max-width: 330px; transform: translateY(150%); transition: transform 0.4s ease; cursor: pointer; }
        #social-proof-toast.show { transform: translateY(0); }

        footer { background: var(--dark-bar); color: #64748b; text-align: center; padding: 2.5rem 4%; font-size: 0.82rem; border-top: 1px solid var(--border); }

        @media (max-width: 992px) { .main-container { grid-template-columns: 1fr; gap: 1.8rem; } }
        @media (max-width: 768px) {
            .market-ticker { flex-direction: column; align-items: flex-start; padding: 0.5rem 4%; gap: 6px; }
            .nav-container { flex-direction: column; align-items: stretch; gap: 0.65rem; }
            .header-actions { width: 100%; justify-content: space-between; }
            .search-box { flex: 1; }
            .search-box input, .search-box input:focus { width: 100%; }
            .hero-card img { height: 235px; opacity: 1; }
            .hero-overlay { position: relative; background: #0b1120; padding: 1.35rem; }
            .hero-actions { flex-direction: column; width: 100%; }
            .hero-actions .cta-btn, .hero-actions .btn-outline { width: 100%; justify-content: center; }
            .feed-grid { grid-template-columns: 1fr; }
        }


    /* v3 pos-analise visual: noticia na primeira tela */
    .tags-bar{display:none!important}
    .market-ticker{font-size:.78rem!important;padding:.35rem 4%!important}
    .tn-follow-bar{padding:.55rem 4%!important}
    .tn-follow-bar a{padding:.45rem .9rem!important;font-size:.85rem!important}
    .sidebar{position:sticky;top:1rem}
    ::-webkit-scrollbar{height:0;width:8px}

    /* v4 cirurgia no topo: manchete na primeira tela */
    .logo{font-size:1.7rem!important}
    .logo-badge{display:none!important}
    .nav-container{padding:.35rem 4%!important}
    .nav-links{gap:.4rem!important}
    .nav-links a,.nav-links button{padding:.35rem .7rem!important;font-size:.85rem!important}
    .header-actions{padding:.3rem 4%!important}
    .ad-banner-top{display:none!important}
    .gooey-blob,.gooey-filter-layer{display:none!important}

    .nav-links .active{background:#b91c1c!important;color:#fff!important}
    </style>
{ga4}
    <style id="tn-redesign-2026">
    /* TechNews PRO redesign 2026-12-12: portal limpo, hierarquia de jornal */
    body{font-family:'Inter',system-ui,sans-serif!important;letter-spacing:-.01em}
    .tags-bar{opacity:.85;scrollbar-width:none}.tags-bar::-webkit-scrollbar{display:none}
    .ad-banner-top{max-width:728px;margin:.8rem auto;opacity:.92}
    .section-title{font-size:clamp(1.5rem,3.4vw,2.2rem)!important;font-weight:900!important;letter-spacing:-.03em;line-height:1.12}
    .feed-grid{gap:1.4rem!important}
    .news-card,.card{border-radius:18px!important;overflow:hidden;transition:transform .18s ease,box-shadow .18s ease}
    .news-card:hover,.card:hover{transform:translateY(-3px);box-shadow:0 18px 40px rgba(0,0,0,.35)}
    .news-card h3,.card h3{font-size:1.12rem!important;line-height:1.32!important;font-weight:800!important;letter-spacing:-.02em}
    .faq-seo-section{display:none!important}
    #exit-modal,#adblock-modal,#social-proof-toast{display:none!important}
    .newsletter-box{border-radius:20px!important}
    @media(max-width:640px){.section-title{font-size:1.45rem!important}.ad-banner-top{display:none}}
    </style>
</head>
<body>
    <!-- SVG FILTERS (LIQUID GOOEY) -->
    <svg style="width:0;height:0;position:absolute;" aria-hidden="true">
        <defs>
            <filter id="gooey-effect">
                <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="blur" />
                <feColorMatrix in="blur" mode="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 18 -7" result="goo" />
                <feBlend in="SourceGraphic" in2="goo" />
            </filter>
        </defs>
    </svg>

    <div id="progress-bar"></div>
    <div id="ad-honeypot" class="ad-banner adsbox doubleclick sponsor" style="position:absolute; top:-999px; left:-999px; width:10px; height:10px;"></div>

    <!-- MODAL ANTI-ADBLOCK -->
    <div id="adblock-modal">
        <div class="adblock-content">
            <h3 style="font-size:1.3rem; font-weight:900; margin-bottom:0.6rem;">Acesso Restrito pelo AdBlock 🛡️</h3>
            <p style="font-size:0.88rem; color:var(--text-muted);">O <strong>TechNews.PRO</strong> mantém servidores de IA e API pública gratuitos graças aos patrocinadores. Desative seu bloqueador para liberar o terminal completo.</p>
            <button class="adblock-btn" onclick="location.reload()">Já desativei! Liberar Terminal &rarr;</button>
            <button class="adblock-close" onclick="document.getElementById('adblock-modal').style.display='none'">Continuar leitura limitada (Fechar)</button>
        </div>
    </div>

    <!-- MODAL DE INTENÇÃO DE SAÍDA (POSTS VIRAIS KIWIFY 3) -->
    <div id="exit-modal" onclick="document.getElementById('exit-modal').style.display='none'">
        <div class="adblock-content" onclick="event.stopPropagation()">
            <span class="badge-source">⚡ ESPERE! NÃO SAIA DE MÃOS VAZIAS</span>
            <h3 style="font-size:1.35rem; font-weight:900; margin-bottom:0.6rem;">Quer Multiplicar seu Alcance com Posts Virais?</h3>
            <p style="font-size:0.88rem; color:var(--text-muted); margin-bottom:1.3rem;">Descubra a estrutura secreta dos Posts Virais © para atrair milhares de seguidores e vendas todos os dias nas redes sociais.</p>
            <a href="{link_kiwify_3}" target="_blank" rel="noopener noreferrer" class="cta-btn" style="width:100%; justify-content:center; padding:0.85rem;">🎁 Desbloquear Posts Virais © Agora &rarr;</a>
            <button class="adblock-close" onclick="document.getElementById('exit-modal').style.display='none'">Fechar janela</button>
        </div>
    </div>

    <!-- MODAL DE LEITURA RÁPIDA (TIME-TO-VALUE IA) -->
    <div id="reader-modal" onclick="fecharReader()">
        <div class="reader-box" onclick="event.stopPropagation()">
            <img id="r-img" src="" class="reader-img" alt="Capa" referrerpolicy="no-referrer">
            <div class="reader-body">
                <span id="r-source" class="badge-source">Fonte</span>
                <h2 id="r-title" style="margin-bottom: 0.9rem; line-height: 1.3; font-size: 1.25rem;">Título</h2>
                <div class="reader-ai-box">
                    <strong>🤖 Síntese Executiva IA (Time-to-Value):</strong>
                    <p id="r-desc" style="margin-top: 6px;"></p>
                </div>
                <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:1.1rem;">
                    <a id="r-url" href="#" target="_blank" rel="noopener noreferrer" class="cta-btn" style="flex:1; justify-content:center;">Ler Matéria Completa na Fonte &rarr;</a>
                    <button onclick="fecharReader()" class="btn-outline" style="padding:0.6rem 1.1rem;">Fechar</button>
                </div>
                <div class="reader-promo">
                    <p style="font-size:0.82rem; margin-bottom:6px;">🔥 <strong>Destaque PRO:</strong> Crie conteúdos magnéticos e escale vendas com a metodologia <strong>Posts Virais ©</strong>.</p>
                    <a href="{link_kiwify_3}" target="_blank" style="color:var(--primary); font-weight:800; font-size:0.86rem;">Acessar Método Oficial Agora &rarr;</a>
                </div>
            </div>
        </div>
    </div>

    <!-- TOAST DE PROVA SOCIAL -->
    <div id="social-proof-toast" onclick="window.open('{link_kiwify_1}', '_blank')">
        <span style="font-size:1.4rem;">🔥</span>
        <div>
            <div id="toast-text" style="font-weight:700; color:var(--text-main);">Alguém acabou de acessar a Área VIP</div>
            <div style="font-size:0.7rem; color:var(--primary); font-weight:700;">Clique para conhecer o treinamento &rarr;</div>
        </div>
    </div>

    <!-- TICKER E HEADER -->
    <div class="market-ticker">
        <div class="market-items">
            <span><span class="live-dot"></span> <strong>TERMINAL AO VIVO</strong></span>
            {cotacoes_html}
        </div>
        <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap; font-size:0.74rem;">
            <a href="dolar-hoje.html" style="color:#10b981; text-decoration:underline;">💵 Dólar Hoje</a>
            <a href="cotacao-agora.html" style="color:var(--neon); text-decoration:underline;">📊 Calculadora</a>
            <a href="futebol.html" style="color:#22c55e; text-decoration:underline;">⚽ Brasileirão</a>
            <a href="api/v1/noticias.json" target="_blank" style="color:#f59e0b; text-decoration:underline;">🔌 API v1 JSON</a>
            <span>⚡ {data_atualizacao} (BRT)</span>
        </div>
    </div>

    <header>
        <div class="nav-container">
            <a class="logo" onclick="filtrarCategoria('elite', event)">TechNews<span>.PRO</span> <span class="logo-badge">v10.4</span></a>
            
            <div class="gooey-nav-wrapper" id="main-nav-wrapper">
                <div class="gooey-filter-layer">
                    <div class="gooey-blob" id="gooey-blob"></div>
                </div>
                <ul class="nav-links" id="nav-ul-links">
                    <li><button onclick="filtrarCategoria('elite', event)" class="active">🧠 IA &amp; Mercado</button></li>
                    <li><button onclick="filtrarCategoria('Tecnologia', event)">💻 Tech &amp; IA</button></li>
                    <li><button onclick="filtrarCategoria('Finanças', event)">📈 Finanças</button></li>
                    <li><button onclick="filtrarCategoria('Ciência', event)">🚀 Ciência</button></li>
                    <li><button onclick="filtrarCategoria('todos', event)">🔥 Giro Global</button></li>
                    <li><a href="inteligencia-artificial.html" class="hub-link">🌐 Hub IA 3D</a></li>
                    <li><a href="dolar-hoje.html" class="hub-link">💵 Dólar Hoje</a></li>
                    <li><a href="futebol.html" class="hub-link">⚽ Futebol</a></li>
                    <li><a href="politica.html" class="hub-link">🏛️ Política</a></li>
                    <li><a href="famosos.html" class="hub-link">⭐ Famosos</a></li>
                </ul>
            </div>
            
            <div class="header-actions">
                <div class="search-box">
                    <span class="search-icon">🔍</span>
                    <input type="text" id="search-input" placeholder="Buscar notícia..." onkeyup="buscarNoticia()">
                </div>
                <button class="theme-btn" id="theme-toggle-btn" onclick="alternarTema()">🌙</button>
                <a href="{link_kiwify_1}" target="_blank" rel="noopener noreferrer" class="cta-btn">💎 Área VIP</a>
            </div>
        </div>
    </header>
    {barra_seguir}

    <div class="tags-bar">
        <span style="font-size:0.72rem; font-weight:800; color:var(--primary); text-transform:uppercase; flex-shrink:0;">Silos de Autoridade SEO:</span>
        <a href="inteligencia-artificial.html" class="tag-pill">#HubIA3D</a>
        <a href="dolar-hoje.html" class="tag-pill">#DólarHoje</a>
        <a href="cotacao-agora.html" class="tag-pill">#CalculadoraCâmbio</a>
        <a href="bitcoin.html" class="tag-pill">#RadarBitcoin</a>
        <a href="chatgpt.html" class="tag-pill">#RadarChatGPT</a>
        <a href="startups.html" class="tag-pill">#RadarStartups</a>
        <a href="futebol.html" class="tag-pill">#TabelaBrasileirão</a>
        <a href="politica.html" class="tag-pill">#RadarPolítica</a>
        <a href="famosos.html" class="tag-pill">#GiroFamosos</a>
        <a href="{smartlink_url}" target="_blank" class="tag-pill" style="border-color:var(--neon); color:var(--neon);">⚡ Recursos Patrocinados</a>
    </div>

    <!-- BANNER TOPO ADSTERRA (728x90) MOBILE SAFE -->
    <div class="ad-banner-top">
        <script>
          atOptions = {
            'key' : '06959dfe796ac17610a3027d9ede544f',
            'format' : 'iframe',
            'height' : 90,
            'width' : 728,
            'params' : {}
          };
        </script>
        <script src="https://bicea.org/22/06959dfe796ac17610a3027d9ede544f"></script>
    </div>

    <main class="main-container">
        <div class="content-column">
            <!-- HERO GSAP CAROUSEL -->
            <div id="hero-container"></div>

            <h2 class="section-title">
                <span id="titulo-secao">Terminal de Inteligência Artificial, Finanças &amp; Ciência</span>
                <span style="font-size:0.74rem; color:var(--text-muted); font-weight:600;">🔊 Ouça as matérias em áudio</span>
            </h2>
            <div class="feed-grid" id="feed-container"></div>

            <!-- MÁQUINA DE VENDAS EM FAQ (<DETAILS> NATIVO + RICH SNIPPETS GOOGLE) -->
            {faq_section_html}
        </div>

        <aside class="sidebar">
            <div class="widget">
                <div class="widget-title">
                    <span>⚽ Brasileirão Série A</span>
                    <a href="futebol.html" style="font-size:0.74rem; color:var(--neon); text-decoration:underline;">Tabela Completa &rarr;</a>
                </div>
                <div class="table-responsive-wrapper">{widget_futebol_html}</div>
            </div>

            <div class="widget">
                <div class="widget-title">🔥 Mais Lidas no Terminal</div>
                <ul class="trending-list">{trending_section}</ul>
            </div>

            <div class="widget" style="background: linear-gradient(135deg, rgba(239,68,68,0.16), rgba(15,23,42,0.95)); border-color: rgba(239,68,68,0.45); text-align: center;">
                <span class="badge-source" style="margin-bottom:0.5rem;">🤖 LUMI • Ofertas com IA</span>
                <h3 style="margin-bottom: 0.5rem; font-size: 1.05rem;">⚡ Crie Ofertas Irresistíveis com Inteligência Artificial</h3>
                <p style="font-size: 0.82rem; color: var(--text-muted); margin-bottom: 1rem;">Use o sistema LUMI para estruturar, validar e escalar ofertas altamente lucrativas em minutos.</p>
                <a href="{link_kiwify_2}" target="_blank" rel="noopener noreferrer" class="cta-btn" style="width: 100%; justify-content: center; margin-bottom: 8px;">Conhecer o LUMI Agora &rarr;</a>
                <a href="{smartlink_url}" target="_blank" rel="noopener noreferrer" style="font-size:0.74rem; color:var(--text-muted); text-decoration:underline;">Explorar Ferramentas Patrocinadas &rarr;</a>
            </div>

            <!-- OPT-IN VIP LÚDICO SVG -->
            <div class="newsletter-box" id="newsletter-box">
                <div class="optin-avatar-wrap" id="optin-avatar-wrap">
                    <svg viewBox="0 0 100 100" class="optin-svg">
                        <circle cx="50" cy="50" r="45" fill="rgba(255,255,255,0.06)" stroke="var(--primary)" stroke-width="4"/>
                        <circle cx="35" cy="45" r="10" fill="#fff"/>
                        <circle id="pupil-l" cx="35" cy="45" r="4" fill="#03060c"/>
                        <circle cx="65" cy="45" r="10" fill="#fff"/>
                        <circle id="pupil-r" cx="65" cy="45" r="4" fill="#03060c"/>
                        <path id="mouth" d="M 35 70 Q 50 80 65 70" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round"/>
                    </svg>
                </div>
                <div class="optin-status" id="optin-status">AGUARDANDO CREDENCIAIS VIP...</div>
                <h3>💰 O Resumo TechNews VIP</h3>
                <p style="font-size:0.82rem; color:#94a3b8;">Receba diariamente 3 análises de IA, 1 de Mercado e 1 de Esportes direto no seu e-mail.</p>
                <form action="{systeme_url}" method="GET" target="_blank">
                    <input type="email" id="optin-email-input" name="email" placeholder="Digite seu melhor e-mail..." required
                           onfocus="animarOptinFoco(true)" onblur="animarOptinFoco(false)" oninput="animarOptinDigitacao(this.value)">
                    <button type="submit">Liberar Acesso Gratuito &rarr;</button>
                </form>
            </div>

            <div class="widget" style="text-align: center; padding: 1.2rem;">
                <p style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 0.6rem;">🔗 <strong>Silos &amp; Portais Verticais:</strong></p>
                <p style="margin-bottom:6px;"><a href="inteligencia-artificial.html" style="color: var(--neon); font-size: 0.84rem; font-weight: 700; text-decoration: underline;">🧠 Hub IA 3D (WebGL Neural) &rarr;</a></p>
                <p style="margin-bottom:6px;"><a href="dolar-hoje.html" style="color: #10b981; font-size: 0.84rem; font-weight: 700; text-decoration: underline;">💵 Cotação do Dólar Hoje &rarr;</a></p>
                <p style="margin-bottom:6px;"><a href="cotacao-agora.html" style="color: #34d399; font-size: 0.84rem; font-weight: 700; text-decoration: underline;">📊 Calculadora Câmbio &amp; Cripto &rarr;</a></p>
                <p style="margin-bottom:6px;"><a href="futebol.html" style="color: #22c55e; font-size: 0.84rem; font-weight: 700; text-decoration: underline;">⚽ Central Brasileirão Série A &rarr;</a></p>
                <p style="margin-bottom:6px;"><a href="politica.html" style="color: #ef4444; font-size: 0.84rem; font-weight: 700; text-decoration: underline;">🏛️ Radar Política &amp; Brasília &rarr;</a></p>
                <p style="margin-bottom:6px;"><a href="famosos.html" style="color: #d946ef; font-size: 0.84rem; font-weight: 700; text-decoration: underline;">⭐ Giro dos Famosos &rarr;</a></p>
                <p><a href="api/v1/noticias.json" target="_blank" style="color: #f59e0b; font-size: 0.84rem; font-weight: 700; text-decoration: underline;">🔌 API Pública JSON (/api/v1/) &rarr;</a></p>
            </div>

            <div style="text-align: center; width: 100%; overflow: hidden;">
                <span style="font-size: 0.7rem; color: var(--text-muted); display: block; margin-bottom: 5px;">Publicidade</span>
                <script type="text/javascript">
                    atOptions = { 'key' : '8169727725318cd706b493da46602d6f', 'format' : 'iframe', 'height' : 250, 'width' : 300, 'params' : {} };
                </script>
                <script type="text/javascript" src="https://bicea.org/22/8169727725318cd706b493da46602d6f"></script>
            </div>
        </aside>
    </main>

    <footer>
        <p><strong>TechNews.PRO</strong> &copy; {ano_atual} — Ecossistema Automatizado v10.4 Master (Authority Silos, Dynamic FAQ, Three.js WebGL, API v1 &amp; Smart Social Router).</p>
        <p style="margin-top: 8px; font-size: 0.76rem; line-height: 1.8;">
            <a href="index.html" style="color:#94a3b8; margin:0 6px;">Início</a> |
            <a href="inteligencia-artificial.html" style="color:#94a3b8; margin:0 6px;">Hub IA 3D</a> |
            <a href="dolar-hoje.html" style="color:#94a3b8; margin:0 6px;">Dólar Hoje</a> |
            <a href="cotacao-agora.html" style="color:#94a3b8; margin:0 6px;">Cotações</a> |
            <a href="futebol.html" style="color:#94a3b8; margin:0 6px;">Futebol</a> |
            <a href="politica.html" style="color:#94a3b8; margin:0 6px;">Política</a> |
            <a href="famosos.html" style="color:#94a3b8; margin:0 6px;">Famosos</a> |
            <a href="bitcoin.html" style="color:#94a3b8; margin:0 6px;">Bitcoin</a> |
            <a href="chatgpt.html" style="color:#94a3b8; margin:0 6px;">ChatGPT</a> |
            <a href="startups.html" style="color:#94a3b8; margin:0 6px;">Startups</a> |
            <a href="api/v1/noticias.json" style="color:#00f2fe; margin:0 6px;">API v1 JSON</a> |
            <a href="feed.xml" style="color:#94a3b8; margin:0 6px;">RSS Feed</a> |
            <a href="sitemap.xml" style="color:#94a3b8; margin:0 6px;">Sitemap XML</a>
        </p>
    </footer>

    <script>
        const todasNoticias = {noticias_json};
        const categoriasEliteHome = ["Tecnologia", "Finanças", "Ciência"];
        const ofertasKiwify = [
            { badge: "Desenvolvimento Pessoal PRO", titulo: "🧠 Destrave Sua Mentalidade e Alta Performance", desc: "O guia prático de desenvolvimento pessoal para eliminar bloqueios, elevar seu foco e atingir resultados extraordinários.", url: "{link_kiwify_1}", cta: "Acessar Treinamento VIP &rarr;" },
            { badge: "LUMI • Inteligência Artificial", titulo: "🤖 LUMI: Crie Ofertas Lucrativas com IA", desc: "Descubra como usar Inteligência Artificial para modelar, estruturar e escalar ofertas de alta conversão no digital.", url: "{link_kiwify_2}", cta: "Desbloquear Acesso ao LUMI &rarr;" },
            { badge: "Crescimento Acelerado", titulo: "🔥 Posts Virais © — Domine o Algoritmo", desc: "Copie e aplique os padrões exatos dos conteúdos mais virais da internet para atrair audiência qualificada e vender todos os dias.", url: "{link_kiwify_3}", cta: "Garantir Acesso aos Posts Virais &rarr;" }
        ];

        (function restaurarTemaSalvo() {
            try {
                const salvo = localStorage.getItem('technews_theme');
                if (salvo === 'light' || salvo === 'dark') {
                    document.documentElement.setAttribute('data-theme', salvo);
                    const btn = document.getElementById('theme-toggle-btn');
                    if (btn) btn.innerHTML = salvo === 'dark' ? '🌙' : '☀️';
                }
            } catch (e) {}
        })();

        const navWrapper = document.getElementById('main-nav-wrapper');
        const navUl = document.getElementById('nav-ul-links');

        function moverGooeyBlob(btnTarget) {
            const blob = document.getElementById('gooey-blob');
            if (!blob || !navWrapper || !btnTarget) return;
            const btnRect = btnTarget.getBoundingClientRect();
            const wrapRect = navWrapper.getBoundingClientRect();
            const leftPos = (btnRect.left - wrapRect.left) + navWrapper.scrollLeft;
            blob.style.transform = `translateX(${leftPos - 6}px)`;
            blob.style.width = `${btnRect.width}px`;
        }

        if (navWrapper && navUl) {
            navWrapper.addEventListener('scroll', function() {
                const activeBtn = navUl.querySelector('button.active') || navUl.querySelector('a.active');
                if (activeBtn) moverGooeyBlob(activeBtn);
            }, { passive: true });
            window.addEventListener('resize', function() {
                const activeBtn = navUl.querySelector('button.active') || navUl.querySelector('a.active');
                if (activeBtn) moverGooeyBlob(activeBtn);
            });
            if (document.fonts && document.fonts.ready) {
                document.fonts.ready.then(function() {
                    const activeBtn = navUl.querySelector('button.active') || navUl.querySelector('a.active');
                    if (activeBtn) moverGooeyBlob(activeBtn);
                });
            }
        }

        function animarOptinFoco(ativo) {
            const box = document.getElementById('newsletter-box');
            const status = document.getElementById('optin-status');
            const mouth = document.getElementById('mouth');
            if (!box || !status || !mouth) return;
            if (ativo) {
                box.classList.add('focused');
                status.innerText = 'ANALISANDO DIGITAÇÃO...';
                mouth.setAttribute('d', 'M 35 75 Q 50 65 65 75');
            } else {
                box.classList.remove('focused');
                status.innerText = 'AGUARDANDO CREDENCIAIS VIP...';
                mouth.setAttribute('d', 'M 35 70 Q 50 80 65 70');
                document.getElementById('pupil-l').setAttribute('cx', '35');
                document.getElementById('pupil-r').setAttribute('cx', '65');
            }
        }
        function animarOptinDigitacao(valor) {
            const status = document.getElementById('optin-status');
            const pL = document.getElementById('pupil-l');
            const pR = document.getElementById('pupil-r');
            const mouth = document.getElementById('mouth');
            if (!status || !pL || !pR || !mouth) return;

            const maxOffset = 6;
            const chars = Math.min(valor.length, 25);
            const offset = (chars / 25) * maxOffset * 2 - maxOffset;
            pL.setAttribute('cx', 35 + offset);
            pR.setAttribute('cx', 65 + offset);

            if (valor.includes('@') && valor.includes('.')) {
                status.innerText = 'E-MAIL VIP VALIDADO! CLIQUE PARA LIBERAR';
                status.style.color = '#10b981';
                mouth.setAttribute('d', 'M 35 65 Q 50 85 65 65');
            } else if (valor.length > 2) {
                status.innerText = 'SINCRONIZANDO TERMINAL...';
                status.style.color = '#00f2fe';
                mouth.setAttribute('d', 'M 35 75 Q 50 65 65 75');
            } else {
                status.innerText = 'DIGITE SEU MELHOR E-MAIL...';
                status.style.color = 'var(--neon)';
            }
        }

        function aplicarTeiaSEO(texto) {
            if (!texto) return "";
            let t = texto;
            t = t.replace(/\\b(inteligência artificial|IA)\\b/i, '<a href="inteligencia-artificial.html" class="seo-internal-link">$1</a>');
            t = t.replace(/\\b(dólar)\\b/i, '<a href="dolar-hoje.html" class="seo-internal-link">$1</a>');
            t = t.replace(/\\b(euro|câmbio)\\b/i, '<a href="cotacao-agora.html" class="seo-internal-link">$1</a>');
            t = t.replace(/\\b(brasileirão|futebol|série a)\\b/i, '<a href="futebol.html" class="seo-internal-link">$1</a>');
            t = t.replace(/\\b(bitcoin|criptomoedas|cripto)\\b/i, '<a href="bitcoin.html" class="seo-internal-link">$1</a>');
            t = t.replace(/\\b(chatgpt|openai)\\b/i, '<a href="chatgpt.html" class="seo-internal-link">$1</a>');
            t = t.replace(/\\b(startup|startups)\\b/i, '<a href="startups.html" class="seo-internal-link">$1</a>');
            return t;
        }

        window.onscroll = function() {
            var winScroll = document.body.scrollTop || document.documentElement.scrollTop;
            var height = document.documentElement.scrollHeight - document.documentElement.clientHeight;
            document.getElementById("progress-bar").style.width = ((winScroll / height) * 100) + "%";
        };

        function alternarTema() {
            const htmlEl = document.documentElement;
            const btn = document.getElementById('theme-toggle-btn');
            const novo = htmlEl.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
            htmlEl.setAttribute('data-theme', novo);
            btn.innerHTML = novo === 'dark' ? '🌙' : '☀️';
            try { localStorage.setItem('technews_theme', novo); } catch (e) {}
        }

        function falarNoticia(idx, event) {
            if (event) event.stopPropagation();
            if ('speechSynthesis' in window) {
                window.speechSynthesis.cancel();
                const art = todasNoticias[idx];
                const msg = new SpeechSynthesisUtterance(art.title + ". " + art.desc);
                msg.lang = 'pt-BR';
                msg.rate = 1.08;
                window.speechSynthesis.speak(msg);
            }
        }

        function abrirReader(idx) {
            const art = todasNoticias[idx];
            pausarHero(true);
            document.getElementById('r-img').src = art.img;
            document.getElementById('r-source').innerText = art.source + " • " + art.categoria;
            document.getElementById('r-title').innerText = art.title;
            document.getElementById('r-desc').innerHTML = aplicarTeiaSEO(art.desc);
            document.getElementById('r-url').href = art.materia || art.url;
            document.getElementById('reader-modal').style.display = 'flex';
        }
        function fecharReader() {
            document.getElementById('reader-modal').style.display = 'none';
            pausarHero(false);
            if ('speechSynthesis' in window) window.speechSynthesis.cancel();
        }

        function responderQuiz(urlDestino, btnEl) {
            const originalText = btnEl.innerHTML;
            btnEl.innerHTML = "<span>⏳ Calculando sua rota ideal...</span>";
            btnEl.style.background = "#10b981";
            btnEl.style.color = "#fff";
            setTimeout(function() {
                window.open(urlDestino, '_blank');
                btnEl.innerHTML = originalText;
                btnEl.style.background = "";
                btnEl.style.color = "";
            }, 450);
        }

        let heroSlides = [];
        let heroIndex = 0;
        let mainHeroTimeline = null;
        let heroFallbackTimer = null;
        let heroCycleId = 0;
        let heroHoverPausado = false;
        let touchStartX = 0;
        let touchEndX = 0;

        function pararCicloHero() {
            heroCycleId++;
            if (mainHeroTimeline) {
                mainHeroTimeline.kill();
                mainHeroTimeline = null;
            }
            if (heroFallbackTimer) {
                clearTimeout(heroFallbackTimer);
                heroFallbackTimer = null;
            }
            if (window.gsap) {
                gsap.killTweensOf("#hero-gsap-bar");
            }
        }

        function renderizarSlideHero(idx) {
            pararCicloHero();
            if (!heroSlides || heroSlides.length === 0) return;
            heroIndex = (idx + heroSlides.length) % heroSlides.length;
            const slide = heroSlides[heroIndex];
            const globalIdx = todasNoticias.indexOf(slide);
            const container = document.getElementById('hero-container');
            if (!container) return;

            let dotsHtml = '';
            heroSlides.forEach((_, dIdx) => {
                dotsHtml += `<span class="hero-dot ${dIdx === heroIndex ? 'active' : ''}" onclick="irParaSlideHero(${dIdx})"></span>`;
            });

            container.innerHTML = `
                <div class="hero-card" id="hero-swipe-area"
                     onmouseenter="pausarHero(true)" onmouseleave="pausarHero(false)">
                    <div class="hero-progress-wrap"><div class="hero-progress-bar" id="hero-gsap-bar"></div></div>
                    <img id="hero-gsap-img" src="${slide.img}" alt="Destaque" referrerpolicy="no-referrer" onerror="this.src='https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=80'">
                    <div class="hero-overlay" id="hero-gsap-content">
                        <div class="hero-top-meta">
                            <span class="badge-source">🔥 Destaque ${heroIndex + 1}/${heroSlides.length} • ${slide.source}</span>
                            <div class="hero-nav-controls">
                                <button class="hero-nav-btn" onclick="mudarSlideHero(-1)" title="Anterior">&larr;</button>
                                <div class="hero-slide-dots">${dotsHtml}</div>
                                <button class="hero-nav-btn" onclick="mudarSlideHero(1)" title="Próxima">&rarr;</button>
                            </div>
                        </div>
                        <h1>${slide.title}</h1>
                        <p>${aplicarTeiaSEO(slide.desc)}</p>
                        <div class="hero-actions">
                            <button onclick="abrirReader(${globalIdx})" class="cta-btn">⚡ Síntese Executiva IA</button>
                            <button onclick="falarNoticia(${globalIdx}, event)" class="btn-outline" style="background:rgba(255,255,255,0.08); color:#fff;">🔊 Ouvir</button>
                            <a href="${slide.materia || slide.url}" target="_blank" rel="noopener noreferrer" class="btn-outline" style="background:rgba(255,255,255,0.14); color:#fff;">Fonte Oficial &rarr;</a>
                        </div>
                    </div>
                </div>
            `;

            const swipeArea = document.getElementById('hero-swipe-area');
            if (swipeArea) {
                swipeArea.addEventListener('touchstart', function(e) {
                    touchStartX = e.changedTouches[0].screenX;
                    pausarHero(true);
                }, { passive: true });
                swipeArea.addEventListener('touchend', function(e) {
                    touchEndX = e.changedTouches[0].screenX;
                    pausarHero(false);
                    const deltaX = touchEndX - touchStartX;
                    if (Math.abs(deltaX) > 40) {
                        deltaX < 0 ? mudarSlideHero(1) : mudarSlideHero(-1);
                    }
                }, { passive: true });
            }

            iniciarCicloTimelineHero(heroCycleId);
        }

        function iniciarCicloTimelineHero(idAtual) {
            const bar = document.getElementById('hero-gsap-bar');
            if (!bar || heroSlides.length <= 1) return;

            if (window.gsap) {
                gsap.fromTo("#hero-gsap-img", { scale: 1.08, opacity: 0.35 }, { scale: 1, opacity: 0.82, duration: 0.8, ease: "power2.out" });
                gsap.fromTo("#hero-gsap-content", { y: 25, opacity: 0 }, { y: 0, opacity: 1, duration: 0.6, ease: "power2.out" });

                mainHeroTimeline = gsap.timeline({
                    paused: heroHoverPausado,
                    onComplete: function() {
                        if (idAtual === heroCycleId && !heroHoverPausado) {
                            renderizarSlideHero(heroIndex + 1);
                        }
                    }
                });
                mainHeroTimeline.fromTo(bar, { width: "0%" }, { width: "100%", duration: 5.5, ease: "none" });
            } else {
                heroFallbackTimer = setTimeout(function() {
                    if (idAtual === heroCycleId && !heroHoverPausado) {
                        renderizarSlideHero(heroIndex + 1);
                    }
                }, 5500);
            }
        }

        function mudarSlideHero(delta) { renderizarSlideHero(heroIndex + delta); }
        function irParaSlideHero(idx) { renderizarSlideHero(idx); }
        function pausarHero(estado) {
            heroHoverPausado = estado;
            if (mainHeroTimeline) {
                estado ? mainHeroTimeline.pause() : mainHeroTimeline.play();
            }
        }

        function renderizarLista(lista) {
            if (!lista || lista.length === 0) {
                pararCicloHero();
                document.getElementById('hero-container').innerHTML = '';
                document.getElementById('feed-container').innerHTML = '<div style="grid-column: 1 / -1; padding:2.5rem; text-align:center; color:var(--text-muted); background:var(--card-bg); border-radius:12px; border:1px solid var(--border);">🔍 Nenhuma notícia encontrada para este filtro no momento.</div>';
                return;
            }

            heroSlides = lista.slice(0, Math.min(4, lista.length));
            renderizarSlideHero(0);

            const inicioFeed = lista.length > 6 ? heroSlides.length : 1;
            let feedHtml = '';
            let adCount = 0;
            lista.slice(inicioFeed, inicioFeed + 15).forEach((art, idx) => {
                const globalIdx = todasNoticias.indexOf(art);
                const zapTexto = encodeURIComponent("🚨 Olha essa notícia no TechNews PRO: " + art.title + " - " + window.location.href);
                feedHtml += `
                <article class="news-card">
                    <div class="card-img-wrapper">
                        <span class="card-tag">${art.source}</span>
                        <img src="${art.img}" alt="Capa" referrerpolicy="no-referrer" onerror="this.src='https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=80'">
                        <div class="card-floating-btns">
                            <button class="audio-btn" onclick="falarNoticia(${globalIdx}, event)">🔊 Ouvir</button>
                            <a href="https://api.whatsapp.com/send?text=${zapTexto}" target="_blank" class="zap-btn" title="Compartilhar no WhatsApp">📲</a>
                        </div>
                    </div>
                    <div class="card-body">
                        <div class="card-meta">
                            <span>📅 ${art.date}</span>
                            <span style="color:var(--primary)">● ${art.categoria}</span>
                        </div>
                        <h3 class="card-title">${art.title}</h3>
                        <p class="card-desc">${aplicarTeiaSEO(art.desc)}</p>
                        <div class="card-footer-btns">
                            <button onclick="abrirReader(${globalIdx})" class="btn-outline">⚡ Resumo IA</button>
                            <a href="${art.materia || art.url}" target="_blank" rel="noopener noreferrer" class="read-btn">Ler Fonte &rarr;</a>
                        </div>
                    </div>
                </article>
                `;

                if (idx === 0) {
                    feedHtml += `
                    <div class="quiz-card">
                        <span class="quiz-badge">🎯 Interativo • Recomendação IA</span>
                        <h3 style="font-size:1.05rem; margin-bottom:0.35rem;">Qual é a sua meta número #1 para os próximos 30 dias?</h3>
                        <p style="font-size:0.78rem; color:var(--text-muted); margin-bottom:0.6rem;">Toque na sua prioridade para destravar a ferramenta recomendada:</p>
                        <button class="quiz-btn" onclick="responderQuiz('{link_kiwify_1}', this)">
                            <span>🧠 1. Destravar Mentalidade &amp; Super Profissional IA</span>
                            <span>&rarr;</span>
                        </button>
                        <button class="quiz-btn" onclick="responderQuiz('{link_kiwify_2}', this)">
                            <span>🤖 2. Criar Ofertas Lucrativas com IA (LUMI)</span>
                            <span>&rarr;</span>
                        </button>
                        <button class="quiz-btn" onclick="responderQuiz('{link_kiwify_3}', this)">
                            <span>🔥 3. Multiplicar Alcance e Vendas com Posts Virais</span>
                            <span>&rarr;</span>
                        </button>
                    </div>
                    `;
                }

                if (idx === 2 || idx === 5 || idx === 8) {
                    const oferta = ofertasKiwify[adCount % ofertasKiwify.length];
                    adCount++;
                    feedHtml += `
                    <div class="native-ad-card">
                        <span class="ad-badge">${oferta.badge}</span>
                        <h3 style="margin-bottom:0.6rem;">${oferta.titulo}</h3>
                        <p style="font-size:0.86rem; color:var(--text-muted); margin-bottom:1.1rem;">${oferta.desc}</p>
                        <a href="${oferta.url}" target="_blank" rel="noopener noreferrer" class="cta-btn" style="width: 100%; justify-content:center;">${oferta.cta}</a>
                    </div>
                    `;
                }
            });
            document.getElementById('feed-container').innerHTML = feedHtml;
        }

        function obterNoticiasEliteHome() {
            const elite = todasNoticias.filter(n => categoriasEliteHome.includes(n.categoria));
            return elite.length >= 3 ? elite : todasNoticias;
        }

        function filtrarCategoria(categoria, event) {
            if (event) {
                event.preventDefault();
                document.querySelectorAll('.nav-links button').forEach(btn => btn.classList.remove('active'));
                if (event.currentTarget && event.currentTarget.tagName === 'BUTTON') {
                    event.currentTarget.classList.add('active');
                    moverGooeyBlob(event.currentTarget);
                }
            }
            if (categoria === 'elite') {
                document.getElementById('titulo-secao').innerText = 'Terminal de Inteligência Artificial, Finanças & Ciência';
                renderizarLista(obterNoticiasEliteHome());
            } else if (categoria === 'todos') {
                document.getElementById('titulo-secao').innerText = 'Giro Global em Tempo Real (Todas as Editorias)';
                renderizarLista(todasNoticias);
            } else {
                document.getElementById('titulo-secao').innerText = 'Setor: ' + categoria;
                const filtradas = todasNoticias.filter(n => n.categoria === categoria);
                renderizarLista(filtradas);
            }
        }

        function buscarNoticia() {
            const termo = document.getElementById('search-input').value.toLowerCase();
            const filtradas = todasNoticias.filter(n => n.title.toLowerCase().includes(termo) || n.desc.toLowerCase().includes(termo));
            renderizarLista(filtradas);
        }

        window.addEventListener('load', function() {
            const btnInicial = document.querySelector('.nav-links button.active');
            if (btnInicial) moverGooeyBlob(btnInicial);
        });

        setTimeout(function() {
            var honeypot = document.getElementById('ad-honeypot');
            if (!honeypot || honeypot.offsetHeight === 0 || window.getComputedStyle(honeypot).display === 'none') {
                /* anti-adblock removido 2026-12-12 */
            }
            moverGooeyBlob(document.querySelector('.nav-links button.active'));
        }, 1800);

        let exitMostrado = false;
        document.addEventListener('mouseleave', function(e) {
            if (e.clientY < 0 && !exitMostrado) {
                exitMostrado = true;
                /* exit-intent removido 2026-12-12 */
            }
        });



        // Inicializa a Home focada em IA, Tecnologia, Finanças e Ciência (Alto CPM)
        renderizarLista(obterNoticiasEliteHome());
    </script>

    <!-- SOCIAL BAR FLUTUANTE ADSTERRA -->
    <script data-cfasync="false" src="https://bicea.org/14/7843682dc41b2077e8d78d48efd6360a"></script>
</body>
</html>
"""

# ==============================================================================
# COTAÇÕES EM TEMPO REAL, SCHEMA.ORG (GEO), API PÚBLICA V1 & TEIA DE ARANHA SEO
# ==============================================================================
def obter_dados_cotacoes():
    dados_padrao = {
        "USDBRL": {"nome": "💵 Dólar", "val": "R$ 5,70", "raw": 5.70, "pct": "+0.15%", "classe": "up"},
        "EURBRL": {"nome": "💶 Euro", "val": "R$ 6,18", "raw": 6.18, "pct": "+0.10%", "classe": "up"},
        "BTCBRL": {"nome": "₿ Bitcoin", "val": "R$ 420.000", "raw": 420000.0, "pct": "+1.25%", "classe": "up"}
    }
    try:
        url = "https://economia.awesomeapi.com.br/last/USD-BRL,EUR-BRL,BTC-BRL"
        r = requests.get(url, timeout=6)
        if r.status_code == 200:
            d = r.json()
            for par, label in [("USDBRL", "💵 Dólar"), ("EURBRL", "💶 Euro"), ("BTCBRL", "₿ Bitcoin")]:
                if par in d:
                    val = float(d[par]["bid"])
                    pct = float(d[par]["pctChange"])
                    classe = "up" if pct >= 0 else "down"
                    sinal = "+" if pct >= 0 else ""
                    val_fmt = f"R$ {val:,.2f}" if par != "BTCBRL" else f"R$ {val:,.0f}"
                    dados_padrao[par] = {"nome": label, "val": val_fmt, "raw": val, "pct": f"{sinal}{pct:.2f}%", "classe": classe}
    except:
        pass

    itens_ticker = [
        f'<span class="market-item">{v["nome"]}: <strong>{v["val"]}</strong> <span class="{v["classe"]}">({v["pct"]})</span></span>'
        for v in dados_padrao.values()
    ]
    return " • ".join(itens_ticker), dados_padrao

def exportar_api_publica_json(todas_noticias, dados_cot, tabela_futebol, data_iso):
    try:
        os.makedirs("api/v1", exist_ok=True)
        payload_api = {
            "status": "ok",
            "version": "10.4",
            "portal": "TechNews PRO",
            "documentation_and_source": URL_PORTAL_OFICIAL,
            "updated_at_brt": data_iso,
            "market_rates": {
                "USD_BRL": dados_cot["USDBRL"]["raw"],
                "EUR_BRL": dados_cot["EURBRL"]["raw"],
                "BTC_BRL": dados_cot["BTCBRL"]["raw"]
            },
            "brasileirao_serie_a_top4": tabela_futebol[:4],
            "total_articles": len(todas_noticias),
            "articles": todas_noticias
        }
        with open(CAMINHO_API_JSON, "w", encoding="utf-8") as f:
            json.dump(payload_api, f, ensure_ascii=False, indent=2)
        print(f"API Pública: ✅ Endpoint '{CAMINHO_API_JSON}' exportado com sucesso!")
    except Exception as e:
        print(f"Erro ao exportar API JSON: {e}")

def gerar_schema_json_ld(destaque, dados_cot, data_iso, lista_faqs=None, url_pagina=URL_PORTAL_OFICIAL, nome_pagina="TechNews PRO"):
    usd_val = dados_cot["USDBRL"]["val"]
    eur_val = dados_cot["EURBRL"]["val"]
    btc_val = dados_cot["BTCBRL"]["val"]

    entidades_faq = [
        {
            "@type": "Question",
            "name": "Qual a cotação do Dólar, Euro e Bitcoin hoje?",
            "acceptedAnswer": {
                "@type": "Answer",
                "text": f"Hoje no terminal TechNews PRO, o Dólar comercial opera a {usd_val}, o Euro está cotado a {eur_val} e o Bitcoin negocia em {btc_val}."
            }
        }
    ]
    if lista_faqs:
        for item in lista_faqs:
            entidades_faq.append({
                "@type": "Question",
                "name": item["pergunta"],
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": item["resposta"]
                }
            })

    schema_obj = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "name": nome_pagina,
                "url": url_pagina,
                "description": destaque.get("desc", "Terminal especializado em Inteligência Artificial, Mercado Financeiro, Ciência e Estatísticas em Tempo Real.")
            },
            {
                "@type": "NewsArticle",
                "mainEntityOfPage": url_pagina,
                "headline": destaque.get("title", nome_pagina)[:110],
                "description": destaque.get("desc", ""),
                "image": [destaque.get("img", IMAGENS_FALLBACK_CATEGORIA["Tecnologia"])],
                "datePublished": data_iso,
                "dateModified": data_iso,
                "author": {"@type": "Organization", "name": "TechNews PRO"},
                "publisher": {"@type": "Organization", "name": "TechNews PRO"}
            },
            {
                "@type": "FAQPage",
                "mainEntity": entidades_faq
            }
        ]
    }
    return f'<script type="application/ld+json">{json.dumps(schema_obj, ensure_ascii=False)}</script>'

def aplicar_teia_seo_estatico(texto):
    if not texto:
        return ""
    novo = re.sub(r'(?i)\b(inteligência artificial|IA)\b', f'<a href="{URL_PORTAL_OFICIAL}inteligencia-artificial.html" style="color:#00f2fe; font-weight:700; text-decoration:underline;">\\1</a>', texto, count=1)
    novo = re.sub(r'(?i)\b(dólar)\b', f'<a href="{URL_PORTAL_OFICIAL}dolar-hoje.html" style="color:#10b981; font-weight:700; text-decoration:underline;">\\1</a>', novo, count=1)
    novo = re.sub(r'(?i)\b(euro|câmbio)\b', f'<a href="{URL_PORTAL_OFICIAL}cotacao-agora.html" style="color:#34d399; font-weight:700; text-decoration:underline;">\\1</a>', novo, count=1)
    novo = re.sub(r'(?i)\b(brasileirão|futebol|série a)\b', f'<a href="{URL_PORTAL_OFICIAL}futebol.html" style="color:#22c55e; font-weight:700; text-decoration:underline;">\\1</a>', novo, count=1)
    novo = re.sub(r'(?i)\b(bitcoin|criptomoedas|cripto)\b', f'<a href="{URL_PORTAL_OFICIAL}bitcoin.html" style="color:#f59e0b; font-weight:700; text-decoration:underline;">\\1</a>', novo, count=1)
    return novo

# ==============================================================================
# TRADUÇÃO AUTOMÁTICA PT-BR AUDITADA & SANITIZAÇÃO DE FRASES DO WORDPRESS
# ==============================================================================
def limpar_html_rss(texto_bruto):
    if not texto_bruto:
        return ""
    sem_tags = re.sub(r'<[^>]+>', ' ', texto_bruto)
    limpo = html.unescape(sem_tags)
    limpo = re.sub(r'(?i)O post .*? apareceu primeiro em.*', '', limpo)
    limpo = re.sub(r'(?i)The post .*? appeared first on.*', '', limpo)
    limpo = re.sub(r'(?i)Leia mais em.*', '', limpo)
    limpo = re.sub(r'\s+', ' ', limpo).strip()

    if len(limpo) > 230:
        corte = limpo[:230]
        ultimo_ponto = max(corte.rfind('. '), corte.rfind('! '), corte.rfind('? '))
        if ultimo_ponto > 110:
            limpo = corte[:ultimo_ponto + 1]
        else:
            ultimo_espaco = corte.rfind(' ')
            if ultimo_espaco > 80:
                limpo = corte[:ultimo_espaco].rstrip(',;:-') + "..."
            else:
                limpo = corte + "..."
    return limpo

def detectar_texto_em_ingles(texto):
    if not texto:
        return False
    t = f" {texto.lower()} "
    sinais_pt = ["ã", "õ", "ç", " não ", " para ", " mais ", " sobre ", " após ", " está ", " são "]
    pontos_pt = sum(1 for s in sinais_pt if s in t)
    marcadores_en = [
        " the ", " and ", " with ", " from ", " launches ", " launch ", " announces ", " space ",
        " new ", " how ", " why ", " into ", " after ", " over ", " under ", " between ",
        " could ", " would ", " should ", " their ", " about ", " first ", " next ", "flight",
        "rocket", "satellite", "nasa", "spacex", "developer", "software", "building", "guide",
        "using", "learn", "world", "report", "update", "market", "future", "system", "model"
    ]
    pontos_en = sum(1 for m in marcadores_en if m in t)
    if pontos_en >= 2 and pontos_pt == 0:
        return True
    if pontos_en >= 1 and pontos_pt == 0 and not any(c in t for c in "áéíóúâêôãõç"):
        return True
    return False

def traduzir_fallback_gratuito(texto):
    if not texto:
        return texto
    try:
        q = urllib.parse.quote(texto)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=pt&dt=t&q={q}"
        r = requests.get(url, timeout=6)
        if r.status_code == 200:
            dados = r.json()
            traduzido = "".join([bloco[0] for bloco in dados[0] if bloco and bloco[0]])
            if traduzido:
                return traduzido.strip()
    except:
        pass
    return texto

def garantir_portugues(texto):
    if not texto:
        return ""
    if not detectar_texto_em_ingles(texto):
        return texto
    if OPENAI_API_KEY:
        try:
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {OPENAI_API_KEY}"}
            payload = {
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": "Traduza o texto jornalístico abaixo para Português do Brasil (PT-BR) natural e fluente. Retorne apenas a tradução exata, sem aspas extras."},
                    {"role": "user", "content": texto}
                ],
                "max_tokens": 200,
                "temperature": 0.3
            }
            r = requests.post(url, headers=headers, json=payload, timeout=8)
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"].strip()
        except:
            pass
    return traduzir_fallback_gratuito(texto)

# ==============================================================================
# INTEGRAÇÃO API-FUTEBOL (TABELA BRASILEIRÃO SÉRIE A + WIDGET + HUB)
# ==============================================================================
TABELA_BRASILEIRAO_FALLBACK = [
    {"posicao": 1, "time": "Palmeiras", "pontos": 70, "jogos": 34, "vitorias": 21},
    {"posicao": 2, "time": "Flamengo", "pontos": 68, "jogos": 34, "vitorias": 20},
    {"posicao": 3, "time": "Botafogo", "pontos": 67, "jogos": 34, "vitorias": 20},
    {"posicao": 4, "time": "Fortaleza", "pontos": 64, "jogos": 34, "vitorias": 18},
    {"posicao": 5, "time": "Internacional", "pontos": 62, "jogos": 34, "vitorias": 17},
    {"posicao": 6, "time": "São Paulo", "pontos": 59, "jogos": 34, "vitorias": 17},
    {"posicao": 7, "time": "Cruzeiro", "pontos": 52, "jogos": 34, "vitorias": 14},
    {"posicao": 8, "time": "Bahia", "pontos": 50, "jogos": 34, "vitorias": 14},
    {"posicao": 9, "time": "Corinthians", "pontos": 47, "jogos": 34, "vitorias": 12},
    {"posicao": 10, "time": "Vasco da Gama", "pontos": 45, "jogos": 34, "vitorias": 13},
    {"posicao": 17, "time": "Criciúma", "pontos": 38, "jogos": 34, "vitorias": 9},
    {"posicao": 18, "time": "Red Bull Bragantino", "pontos": 37, "jogos": 34, "vitorias": 8},
    {"posicao": 19, "time": "Cuiabá", "pontos": 30, "jogos": 34, "vitorias": 6},
    {"posicao": 20, "time": "Atlético-GO", "pontos": 26, "jogos": 34, "vitorias": 6}
]

def obter_tabela_brasileirao():
    if API_FUTEBOL_KEY:
        try:
            url = "https://api.api-futebol.com.br/v1/campeonatos/10/tabela"
            headers = {"Authorization": f"Bearer {API_FUTEBOL_KEY.strip()}"}
            r = requests.get(url, headers=headers, timeout=8)
            if r.status_code == 200:
                dados = r.json()
                tabela_limpa = []
                for item in dados:
                    tabela_limpa.append({
                        "posicao": item.get("posicao"),
                        "time": item.get("time", {}).get("nome_popular", "Clube"),
                        "pontos": item.get("pontos", 0),
                        "jogos": item.get("jogos", 0),
                        "vitorias": item.get("vitorias", 0)
                    })
                if tabela_limpa:
                    return tabela_limpa
        except Exception as e:
            print(f"Aviso API-Futebol: {e}")
    return TABELA_BRASILEIRAO_FALLBACK

def gerar_widget_futebol_html(tabela):
    g4 = [t for t in tabela if t["posicao"] <= 4][:4]
    z4 = [t for t in tabela if t["posicao"] >= 17][:4]
    linhas = ""
    for t in g4:
        linhas += f'<tr><td class="g4-badge">{t["posicao"]}º</td><td>{t["time"]}</td><td><strong>{t["pontos"]}</strong></td><td>{t["jogos"]}</td></tr>'
    linhas += '<tr><td colspan="4" style="text-align:center; color:#64748b; font-size:0.68rem; padding:4px;">••• Zona de Rebaixamento (Z4) •••</td></tr>'
    for t in z4:
        linhas += f'<tr><td class="z4-badge">{t["posicao"]}º</td><td>{t["time"]}</td><td><strong>{t["pontos"]}</strong></td><td>{t["jogos"]}</td></tr>'

    return f"""<table class="tabela-futebol"><thead><tr><th>Pos</th><th>Clube</th><th>PTS</th><th>J</th></tr></thead><tbody>{linhas}</tbody></table>"""

def gerar_pagina_futebol(tabela, todas_noticias, dados_cot, data_fmt, data_iso, ano_fmt, lista_faqs):
    linhas_completas = ""
    for t in tabela:
        cor = "#10b981" if t["posicao"] <= 4 else ("#ef4444" if t["posicao"] >= 17 else "#f8fafc")
        linhas_completas += f"""
        <tr style="border-bottom:1px solid rgba(255,255,255,0.06);">
            <td style="padding:11px; font-weight:900; color:{cor};">{t['posicao']}º</td>
            <td style="padding:11px; font-weight:700;">{t['time']}</td>
            <td style="padding:11px; font-weight:900; color:#00f2fe;">{t['pontos']}</td>
            <td style="padding:11px; color:#94a3b8;">{t['jogos']}</td>
            <td style="padding:11px; color:#94a3b8;">{t['vitorias']}</td>
        </tr>
        """

    noticias_esporte = [n for n in todas_noticias if n.get("categoria") == "⚽ Esportes"]
    if not noticias_esporte:
        noticias_esporte = todas_noticias[:4]

    cards_esporte = ""
    for art in noticias_esporte[:6]:
        cards_esporte += f"""
        <article style="background:rgba(17,25,40,0.88); border:1px solid rgba(255,255,255,0.08); border-radius:14px; overflow:hidden; display:flex; flex-direction:column;">
            <img src="{art['img']}" alt="{html.escape(art['title'])}" referrerpolicy="no-referrer" style="width:100%; height:180px; object-fit:cover;" onerror="this.src='{IMAGENS_FALLBACK_CATEGORIA['⚽ Esportes']}'">
            <div style="padding:1.2rem; display:flex; flex-direction:column; flex-grow:1;">
                <span style="font-size:0.7rem; color:#10b981; font-weight:800;">{art['source']} • {art['date']}</span>
                <h3 style="font-size:1.05rem; margin:0.4rem 0 0.7rem 0; color:#f8fafc;">{art['title']}</h3>
                <p style="font-size:0.84rem; color:#94a3b8; margin-bottom:1rem; flex-grow:1;">{art['desc']}</p>
                <a href="{art['url']}" target="_blank" rel="noopener noreferrer" style="background:#10b981; color:#03060c; text-align:center; padding:0.6rem; border-radius:8px; font-weight:800; font-size:0.8rem; text-decoration:none;">Ler Cobertura Esportiva &rarr;</a>
            </div>
        </article>
        """

    destaque_fut = noticias_esporte[0] if noticias_esporte else {"title": "Tabela do Brasileirão Série A Atualizada", "desc": "Classificação completa do Brasileirão Série A.", "img": IMAGENS_FALLBACK_CATEGORIA["⚽ Esportes"]}
    og_fut_title = destaque_fut["title"].replace('"', '&quot;')
    og_fut_img = destaque_fut.get("img", IMAGENS_FALLBACK_CATEGORIA["⚽ Esportes"])
    schema_ld_fut = gerar_schema_json_ld(destaque_fut, dados_cot, data_iso, lista_faqs, f"{URL_PORTAL_OFICIAL}futebol.html", "Tabela do Brasileirão Série A | TechNews PRO")

    html_fut = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="Tabela atualizada do Brasileirão Série A: Classificação completa, pontuação do G4, Z4 e notícias do futebol brasileiro ao vivo.">
    <meta name="robots" content="max-image-preview:large, index, follow">
    <link rel="canonical" href="{URL_PORTAL_OFICIAL}futebol.html">
    <meta property="og:title" content="{og_fut_title}">
    <meta property="og:description" content="Confira a classificação atualizada do Brasileirão Série A (G4 e Z4) e os últimos lances do futebol.">
    <meta property="og:image" content="{og_fut_img}">
    <meta property="og:url" content="{URL_PORTAL_OFICIAL}futebol.html">
    <meta property="og:type" content="website">
    <title>Tabela do Brasileirão Série A Atualizada | G4, Z4 e Jogos | TechNews PRO</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
    {schema_ld_fut}
    <style>
        * {{ box-sizing: border-box; }}
        body {{ background:#070b14; color:#f8fafc; font-family:'Inter',sans-serif; margin:0; line-height:1.6; overflow-x:hidden; }}
        header {{ background:#0f172a; padding:1rem 4%; border-bottom:1px solid rgba(255,255,255,0.08); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem; }}
        .container {{ max-width:1200px; margin:2rem auto; padding:0 4%; }}
        .table-wrap {{ width:100%; overflow-x:auto; -webkit-overflow-scrolling:touch; border-radius:14px; border:1px solid rgba(255,255,255,0.08); margin-bottom:2.5rem; }}
        table {{ width:100%; min-width:340px; border-collapse:collapse; background:rgba(17,25,40,0.9); font-family:'JetBrains Mono',monospace; font-size:0.86rem; }}
        th {{ background:#03060c; color:#94a3b8; text-align:left; padding:13px 11px; font-size:0.76rem; text-transform:uppercase; }}
        .grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(280px, 1fr)); gap:1.5rem; }}
        .ad-top {{ width:100%; overflow-x:auto; text-align:center; margin:1.2rem auto; padding:0 2%; }}
        footer {{ background:#03060c; color:#64748b; text-align:center; padding:2.5rem 4%; margin-top:4rem; border-top:1px solid rgba(255,255,255,0.08); }}
    </style>
</head>
<body>
    <header>
        <a href="index.html" style="font-size:1.6rem; font-weight:900; color:#fff; text-decoration:none;">TechNews<span style="color:#ef4444;">.PRO</span></a>
        <div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap;">
            <a href="index.html" style="color:#94a3b8; text-decoration:none; font-weight:700; font-size:0.85rem;">&larr; Terminal IA &amp; Mercado</a>
            <a href="cotacao-agora.html" style="color:#10b981; text-decoration:none; font-weight:700; font-size:0.85rem;">📊 Cotações</a>
            <a href="{LINK_KIWIFY_1}" target="_blank" style="background:#ef4444; color:#fff; padding:0.5rem 1rem; border-radius:8px; font-weight:800; text-decoration:none; font-size:0.82rem;">💎 Área VIP</a>
        </div>
    </header>
    {barra_seguir_html()}

    <div class="ad-top">
        <script>atOptions={{'key':'06959dfe796ac17610a3027d9ede544f','format':'iframe','height':90,'width':728,'params':{{}}}};</script>
        <script src="https://bicea.org/22/06959dfe796ac17610a3027d9ede544f"></script>
    </div>

    <main class="container">
        <span style="background:rgba(16,185,129,0.15); color:#10b981; border:1px solid #10b981; padding:4px 12px; border-radius:20px; font-size:0.72rem; font-weight:800;">⚽ CENTRAL ESPORTIVA OFICIAL</span>
        <h1 style="font-size:clamp(1.5rem, 4vw, 2.3rem); margin:0.8rem 0; font-weight:900;">Classificação do Brasileirão Série A — Tempo Real</h1>
        <p style="color:#94a3b8; margin-bottom:1.8rem; font-size:0.92rem;">Acompanhe a disputa pelo título, vaga na Libertadores (G4) e luta contra o rebaixamento (Z4). Atualizado em: {data_fmt} (BRT).</p>
        <div class="table-wrap">
            <table>
                <thead>
                    <tr><th>Pos</th><th>Clube</th><th>PTS</th><th>J</th><th>VIT</th></tr>
                </thead>
                <tbody>{linhas_completas}</tbody>
            </table>
        </div>
        <h2 style="font-size:1.3rem; margin-bottom:1.2rem; border-left:4px solid #10b981; padding-left:12px;">Últimas Notícias do Futebol</h2>
        <div class="grid">{cards_esporte}</div>
    </main>
    <footer>
        <p><strong>TechNews.PRO</strong> &copy; {ano_fmt} — Central de Esportes &amp; Estatísticas.</p>
    </footer>
    <script data-cfasync="false" src="https://bicea.org/14/7843682dc41b2077e8d78d48efd6360a"></script>
</body>
</html>"""
    with open("futebol.html", "w", encoding="utf-8") as f:
        f.write(html_fut)

# ==============================================================================
# PÁGINA DEDICADA DE DADOS: DOLAR-HOJE.HTML (COM SCHEMA EXCLUSIVO + FAQ)
# ==============================================================================
def gerar_pagina_dolar_hoje(dados_cot, data_fmt, data_iso, ano_fmt, lista_faqs, faq_section_html):
    usd = dados_cot["USDBRL"]
    eur = dados_cot["EURBRL"]
    btc = dados_cot["BTCBRL"]

    destaque_dolar = {
        "title": f"Dólar Hoje opera a {usd['val']} ({usd['pct']}) — Cotação Comercial Ao Vivo",
        "desc": f"Consulte a cotação comercial do Dólar ({usd['val']}), Euro ({eur['val']}) e Bitcoin ({btc['val']}) em tempo real.",
        "img": IMAGENS_FALLBACK_CATEGORIA["Finanças"]
    }
    schema_ld_dolar = gerar_schema_json_ld(destaque_dolar, dados_cot, data_iso, lista_faqs, f"{URL_PORTAL_OFICIAL}dolar-hoje.html", "Dólar Hoje Ao Vivo | TechNews PRO")

    html_dolar = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="Cotação do Dólar Hoje ({usd['val']}) em tempo real. Conversor atualizado de Dólar Comercial para Real (USD/BRL) e análise cambial.">
    <meta name="robots" content="max-image-preview:large, index, follow">
    <link rel="canonical" href="{URL_PORTAL_OFICIAL}dolar-hoje.html">
    <meta property="og:title" content="Dólar Hoje: {usd['val']} ({usd['pct']}) | Cotação Ao Vivo e Conversor">
    <meta property="og:description" content="Consulte o valor do Dólar Comercial agora e converta qualquer quantia instantaneamente.">
    <meta property="og:image" content="{IMAGENS_FALLBACK_CATEGORIA['Finanças']}">
    <meta property="og:url" content="{URL_PORTAL_OFICIAL}dolar-hoje.html">
    <meta property="og:type" content="website">
    <title>Dólar Hoje: {usd['val']} | Cotação Comercial Ao Vivo e Conversor | TechNews PRO</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
    {schema_ld_dolar}
    <style>
        :root {{ --card-bg: rgba(17, 25, 40, 0.88); --border: rgba(255, 255, 255, 0.12); --neon: #00f2fe; --text-muted: #cbd5e1; }}
        * {{ box-sizing: border-box; }}
        body {{ background:#070b14; color:#f8fafc; font-family:'Inter',sans-serif; margin:0; line-height:1.6; overflow-x:hidden; }}
        header {{ background:#0f172a; padding:1rem 4%; border-bottom:1px solid rgba(255,255,255,0.08); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem; }}
        .container {{ max-width:980px; margin:2.5rem auto; padding:0 4%; }}
        .hero-dolar {{ background:linear-gradient(145deg, rgba(16,185,129,0.16), rgba(15,23,42,0.95)); border:1px solid rgba(16,185,129,0.45); border-radius:18px; padding:2.2rem; text-align:center; }}
        .big-val {{ font-size:clamp(2.4rem, 6vw, 3.6rem); font-weight:900; font-family:'JetBrains Mono',monospace; color:#10b981; margin:0.5rem 0; }}
        .conv-row {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:1rem; margin-top:1.5rem; }}
        input {{ width:100%; padding:0.85rem; border-radius:10px; border:1px solid rgba(255,255,255,0.2); background:#03060c; color:#00f2fe; font-size:1.1rem; font-family:'JetBrains Mono',monospace; font-weight:700; }}
        footer {{ background:#03060c; color:#64748b; text-align:center; padding:2.5rem 4%; margin-top:4rem; border-top:1px solid rgba(255,255,255,0.08); }}
    </style>
</head>
<body>
    <header>
        <a href="index.html" style="font-size:1.6rem; font-weight:900; color:#fff; text-decoration:none;">TechNews<span style="color:#ef4444;">.PRO</span></a>
        <div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap;">
            <a href="index.html" style="color:#94a3b8; text-decoration:none; font-weight:700; font-size:0.85rem;">&larr; Terminal IA &amp; Mercado</a>
            <a href="cotacao-agora.html" style="color:#00f2fe; text-decoration:none; font-weight:700; font-size:0.85rem;">📊 Painel Multi-Moedas</a>
            <a href="{LINK_KIWIFY_1}" target="_blank" style="background:#ef4444; color:#fff; padding:0.5rem 1rem; border-radius:8px; font-weight:800; text-decoration:none; font-size:0.82rem;">💎 Área VIP</a>
        </div>
    </header>
    {barra_seguir_html()}
    <main class="container">
        <div class="hero-dolar">
            <span style="background:#10b981; color:#03060c; padding:4px 12px; border-radius:20px; font-size:0.72rem; font-weight:900;">💵 CÂMBIO COMERCIAL AO VIVO</span>
            <h1 style="font-size:clamp(1.5rem, 4vw, 2.2rem); margin-top:0.8rem;">Valor do Dólar Comercial Hoje (USD/BRL)</h1>
            <div class="big-val">{usd['val']}</div>
            <p style="color:#cbd5e1; font-weight:700;">Variação nas últimas 24h: <span style="color:#10b981;">{usd['pct']}</span> • Atualizado em {data_fmt} (BRT)</p>
            <div class="conv-row">
                <div>
                    <label style="font-size:0.78rem; color:#94a3b8; display:block; margin-bottom:6px;">🇺🇸 Quantia em Dólar (USD)</label>
                    <input type="number" id="usd-in" value="100" step="any" oninput="calcDolar(true)">
                </div>
                <div>
                    <label style="font-size:0.78rem; color:#94a3b8; display:block; margin-bottom:6px;">🇧🇷 Valor Convertido em Reais (BRL)</label>
                    <input type="number" id="brl-in" step="any" oninput="calcDolar(false)">
                </div>
            </div>
            <p style="margin-top:1.4rem; font-size:0.84rem; color:#94a3b8;">Outras referências agora: Euro a <strong>{eur['val']}</strong> | Bitcoin a <strong>{btc['val']}</strong></p>
        </div>
        {faq_section_html}
    </main>
    <footer><p><strong>TechNews.PRO</strong> &copy; {ano_fmt} — Monitor Cambial Automatizado.</p></footer>
    <script>
        const tx = {usd['raw']};
        function calcDolar(fromUsd) {{
            const u = document.getElementById('usd-in');
            const b = document.getElementById('brl-in');
            if (fromUsd) {{
                b.value = ((parseFloat(u.value) || 0) * tx).toFixed(2);
            }} else {{
                u.value = ((parseFloat(b.value) || 0) / tx).toFixed(2);
            }}
        }}
        calcDolar(true);
    </script>
    <script data-cfasync="false" src="https://bicea.org/14/7843682dc41b2077e8d78d48efd6360a"></script>
</body>
</html>"""
    with open("dolar-hoje.html", "w", encoding="utf-8") as f:
        f.write(html_dolar)

# ==============================================================================
# INTELIGÊNCIA ARTIFICIAL: TRADUÇÃO PT-BR + DISCOVER + TIME-TO-VALUE
# ==============================================================================
def otimizar_noticia_com_ia(noticia):
    noticia["title"] = garantir_portugues(noticia.get("title", ""))
    noticia["desc"] = limpar_html_rss(garantir_portugues(noticia.get("desc", "")))

    if not OPENAI_API_KEY:
        return noticia

    titulo_orig = noticia.get("title", "")
    desc_orig = noticia.get("desc", "")
    try:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {OPENAI_API_KEY}"}
        prompt = (
            f"Título original: {titulo_orig}\nResumo original: {desc_orig}\n\n"
            "Retorne um JSON estrito em Português do Brasil (PT-BR) com duas chaves: 'titulo' e 'resumo'.\n"
            "1. Se o conteúdo estiver em inglês ou outro idioma, traduza 100% para Português do Brasil.\n"
            "2. Em 'titulo': Reescreva o título para o Google Discover usando Dissonância Cognitiva e curiosidade jornalística (máximo 100 caracteres, frase completa).\n"
            "3. Em 'resumo': Entregue o 'Time-to-Value' (o fato principal e o impacto prático imediato) em 2 frases completas e sem cortar palavras no final."
        )
        payload = {
            "model": "gpt-4o-mini",
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "Você é um editor-chefe especialista em Google Discover e SEO no Brasil. Responda sempre em Português do Brasil e apenas em JSON válido."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 200,
            "temperature": 0.7
        }
        r = requests.post(url, headers=headers, json=payload, timeout=10)
        if r.status_code == 200:
            dados_ia = json.loads(r.json()["choices"][0]["message"]["content"])
            if dados_ia.get("titulo"):
                noticia["title"] = dados_ia["titulo"].strip()
            if dados_ia.get("resumo"):
                noticia["desc"] = limpar_html_rss(dados_ia["resumo"].strip())
    except Exception as e:
        print(f"Aviso IA otimização: {e}")
    return noticia

# ==============================================================================
# FÁBRICA DE VÍDEOS 9:16 SPLIT-SCREEN (ZERO ESPAÇO AZUL + MARGENS LARGAS)
# ==============================================================================
def obter_fonte_segura(tamanho):
    caminhos_candidatos = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "Roboto-Bold.ttf"
    ]
    for c in caminhos_candidatos:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, tamanho)
            except:
                pass
    if not os.path.exists("Roboto-Bold.ttf"):
        try:
            r = requests.get("https://cdnjs.cloudflare.com/ajax/libs/ink/3.1.10/fonts/Roboto/roboto-bold-webfont.ttf", timeout=8)
            if r.status_code == 200:
                with open("Roboto-Bold.ttf", "wb") as f:
                    f.write(r.content)
                return ImageFont.truetype("Roboto-Bold.ttf", tamanho)
        except:
            pass
    return ImageFont.load_default()

def desenhar_texto_centralizado(draw, y, texto, fonte, cor, largura_canvas=1080):
    try:
        bbox = draw.textbbox((0, 0), texto, font=fonte)
        larg_texto = bbox[2] - bbox[0]
    except:
        larg_texto = len(texto) * 24
    x = max(55, (largura_canvas - larg_texto) // 2)
    draw.text((x, y), texto, fill=cor, font=fonte)

def baixar_imagem_validada(url):
    if not url or not url.startswith("http"):
        return None
    headers_img = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
        "Referer": "https://www.google.com/"
    }
    try:
        r = requests.get(url, headers=headers_img, timeout=10, allow_redirects=True)
        if r.status_code == 200 and len(r.content) > 2500:
            im = Image.open(io.BytesIO(r.content)).convert("RGB")
            if im.width >= 150 and im.height >= 150:
                return im
    except:
        pass
    return None

def criar_painel_grafico_emergencia(largura, altura_metade, texto_tarja, cor_tarja):
    im = Image.new("RGB", (largura, altura_metade), (12, 18, 34))
    dr = ImageDraw.Draw(im, "RGBA")
    for y in range(0, altura_metade, 60):
        dr.line([(0, y), (largura, y)], fill=(255, 255, 255, 18), width=1)
    for x in range(0, largura, 60):
        dr.line([(x, 0), (x, altura_metade)], fill=(255, 255, 255, 18), width=1)
    dr.ellipse([(290, 230), (790, 730)], outline=cor_tarja, width=8)
    f_grande = obter_fonte_segura(56)
    f_sub = obter_fonte_segura(34)
    desenhar_texto_centralizado(dr, 420, "TECHNEWS.PRO", f_grande, (255, 255, 255, 255), largura)
    desenhar_texto_centralizado(dr, 500, texto_tarja, f_sub, cor_tarja, largura)
    return im

def garantir_audio_por_categoria(categoria=""):
    cat_lower = (categoria or "").lower()
    mapa_mp3 = [
        (["política", "politica", "finanças", "financas"], "audio_politica.mp3"),
        (["famosos", "celebridades"], "audio_famosos.mp3"),
        (["futebol", "esporte"], "audio_futebol.mp3"),
        (["tecnologia", "ciência", "ciencia"], "audio_tech.mp3")
    ]
    for chaves, arq_mp3 in mapa_mp3:
        if any(k in cat_lower for k in chaves) and os.path.exists(arq_mp3):
            return arq_mp3
    if os.path.exists("alerta.mp3"):
        return "alerta.mp3"

    caminho_wav = "alerta_plantao.wav"
    taxa_amostragem = 44100
    duracao = 6.5
    total_frames = int(taxa_amostragem * duracao)

    with wave.open(caminho_wav, 'w') as wav_file:
        wav_file.setparams((1, 2, taxa_amostragem, total_frames, 'NONE', 'not compressed'))
        for i in range(total_frames):
            t = i / taxa_amostragem
            if "política" in cat_lower or "finanças" in cat_lower:
                if t < 0.35 or (0.45 <= t < 0.8) or (0.9 <= t < 1.35):
                    freq = 880.0 if int(t * 12) % 2 == 0 else 659.25
                    val = int(15500 * math.sin(2 * math.pi * freq * t))
                else:
                    pulso = 0.55 + 0.45 * math.sin(2 * math.pi * 2.5 * t)
                    val = int(10500 * pulso * math.sin(2 * math.pi * 98.0 * t))
            elif "famosos" in cat_lower:
                if t < 0.9:
                    freq = 320.0 + (480.0 * (t / 0.9))
                    val = int(14500 * math.sin(2 * math.pi * freq * t))
                else:
                    env = 0.5 + 0.5 * math.sin(2 * math.pi * 3.5 * t)
                    val = int(11000 * env * (0.6 * math.sin(2 * math.pi * 523.25 * t) + 0.4 * math.sin(2 * math.pi * 659.25 * t)))
            elif "futebol" in cat_lower or "esporte" in cat_lower:
                if t < 0.75:
                    freq = 1320.0 + 140.0 * math.sin(2 * math.pi * 28.0 * t)
                    val = int(15000 * math.sin(2 * math.pi * freq * t))
                else:
                    batida = 1.0 if (int(t * 4.5) % 2 == 0) else 0.35
                    val = int(12500 * batida * math.sin(2 * math.pi * 146.83 * t))
            else:
                notas_cyber = [523.25, 659.25, 783.99, 1046.50]
                if t < 1.6:
                    freq = notas_cyber[int(t * 10) % 4]
                    val = int(13500 * math.sin(2 * math.pi * freq * t))
                else:
                    pulso = 0.6 + 0.4 * math.sin(2 * math.pi * 4.0 * t)
                    val = int(10000 * pulso * (0.7 * math.sin(2 * math.pi * 130.81 * t) + 0.3 * math.sin(2 * math.pi * 261.63 * t)))

            wav_file.writeframesraw(struct.pack('<h', max(-32767, min(32767, val))))
    return caminho_wav

def limpar_emojis_para_pillow(texto):
    return re.sub(r'[^\x00-\x7F\xC0-\xFF\u2000-\u206F]+', '', texto).strip()

def obter_config_visual_editoria(categoria=""):
    c = (categoria or "").lower()
    if "política" in c:
        return "PLANTÃO POLÍTICA", (220, 38, 38, 255)
    elif "famosos" in c:
        return "GIRO DOS FAMOSOS", (217, 70, 239, 255)
    elif "finanças" in c:
        return "MERCADO & ECONOMIA", (16, 185, 129, 255)
    elif "ciência" in c:
        return "CIÊNCIA & ESPAÇO", (59, 130, 246, 255)
    elif "futebol" in c or "esporte" in c:
        return "PLANTÃO ESPORTIVO", (34, 197, 94, 255)
    return "RADAR TECH & IA", (239, 68, 68, 255)

def gerar_video_reel_noticia(noticia, caminho_saida="noticia_urgente.mp4"):
    if not PIL_DISPONIVEL or not MOVIEPY_DISPONIVEL:
        print("Fábrica de Vídeos: Pillow ou MoviePy não disponíveis. Pulando.")
        return None
    try:
        largura, altura = 1080, 1920
        altura_metade = 960
        canvas = Image.new("RGB", (largura, altura), (7, 11, 20))

        categoria_not = noticia.get("categoria", "Tecnologia")
        texto_tarja, cor_tarja = obter_config_visual_editoria(categoria_not)

        img_topo = baixar_imagem_validada(noticia.get("img", ""))
        if img_topo is None:
            url_reserva = IMAGENS_FALLBACK_CATEGORIA.get(categoria_not, IMAGENS_FALLBACK_CATEGORIA["Tecnologia"])
            print(f"Fábrica de Vídeos: Aplicando Fallback HD da categoria '{categoria_not}'...")
            img_topo = baixar_imagem_validada(url_reserva)

        if img_topo is None:
            img_topo = criar_painel_grafico_emergencia(largura, altura_metade, texto_tarja, cor_tarja)
        else:
            prop_alvo = largura / altura_metade
            prop_img = img_topo.width / img_topo.height
            if prop_img > prop_alvo:
                nova_alt = altura_metade
                nova_larg = int(altura_metade * prop_img)
            else:
                nova_larg = largura
                nova_alt = int(largura / prop_img)
            resampler = getattr(Image, "Resampling", Image).LANCZOS
            img_topo = img_topo.resize((nova_larg, nova_alt), resampler)
            esq = (nova_larg - largura) // 2
            topo = (nova_alt - altura_metade) // 2
            img_topo = img_topo.crop((esq, topo, esq + largura, topo + altura_metade))
            img_topo = ImageEnhance.Contrast(img_topo).enhance(1.06)

        canvas.paste(img_topo, (0, 0))

        draw = ImageDraw.Draw(canvas, "RGBA")
        draw.rectangle([(0, altura_metade), (largura, altura)], fill=(7, 11, 20, 255))

        draw.rectangle([(0, 954), (largura, 966)], fill=cor_tarja)
        draw.rectangle([(85, 916), (largura - 85, 1008)], fill=cor_tarja)

        fonte_tarja = obter_fonte_segura(38)
        fonte_titulo = obter_fonte_segura(50)
        fonte_fonte = obter_fonte_segura(27)
        fonte_cta = obter_fonte_segura(33)

        desenhar_texto_centralizado(draw, 938, f"• {texto_tarja} | TECHNEWS.PRO •", fonte_tarja, (255, 255, 255, 255), largura)

        fonte_org = limpar_emojis_para_pillow(noticia.get("source", "Portal Oficial")).upper()
        desenhar_texto_centralizado(draw, 1036, f"FONTE: {fonte_org}  •  COBERTURA EM TEMPO REAL", fonte_fonte, (148, 163, 184, 255), largura)

        titulo_pt = garantir_portugues(noticia.get("title", "Notícia Urgente em Tempo Real"))
        titulo_limpo = limpar_emojis_para_pillow(titulo_pt).upper()
        linhas = textwrap.wrap(titulo_limpo, width=20)[:6]
        y_texto = 1108
        for idx_l, linha in enumerate(linhas):
            cor_linha = (255, 215, 0, 255) if idx_l < 2 else (248, 250, 252, 255)
            desenhar_texto_centralizado(draw, y_texto, linha, fonte_titulo, cor_linha, largura)
            y_texto += 78

        draw.rectangle([(85, 1685), (largura - 85, 1800)], fill=(16, 185, 129, 255))
        desenhar_texto_centralizado(draw, 1723, "LEIA COMPLETO NO LINK DOS COMENTÁRIOS", fonte_cta, (255, 255, 255, 255), largura)

        caminho_frame = "frame_reel_temp.jpg"
        canvas.save(caminho_frame, quality=94)

        caminho_audio = garantir_audio_por_categoria(categoria_not)
        audio_clip = AudioFileClip(caminho_audio)
        duracao_final = min(7.0, audio_clip.duration) if audio_clip.duration else 6.5
        audio_clip = audio_clip.subclip(0, duracao_final)

        video_clip = ImageClip(caminho_frame).set_duration(duracao_final).set_audio(audio_clip)
        video_clip.write_videofile(
            caminho_saida,
            fps=24,
            codec="libx264",
            audio_codec="aac",
            preset="ultrafast",
            ffmpeg_params=["-pix_fmt", "yuv420p"],
            logger=None
        )
        video_clip.close()
        audio_clip.close()
        if os.path.exists(caminho_saida):
            print(f"Fábrica de Vídeos: ✅ Reel Split-Screen 9:16 gerado com sucesso!")
            return caminho_saida
    except Exception as e:
        print(f"Fábrica de Vídeos Erro: {e}")
    return None

def limpar_arquivos_temporarios_midia():
    for arq in ["noticia_urgente.mp4", "frame_reel_temp.jpg", "alerta_plantao.wav"]:
        if os.path.exists(arq):
            try:
                os.remove(arq)
            except:
                pass

# ==============================================================================
# AGENTES SOCIAIS OMNICHANNEL COM ROUTER INTELIGENTE POR CATEGORIA
# ==============================================================================
def disparar_onesignal_push(noticia):
    if not ONESIGNAL_APP_ID or not ONESIGNAL_REST_KEY or not noticia:
        return False
    try:
        titulo_pt = garantir_portugues(noticia.get("title", ""))
        desc_pt = limpar_html_rss(garantir_portugues(noticia.get("desc", "")))
        titulo_curto = titulo_pt[:55] + "..." if len(titulo_pt) > 55 else titulo_pt
        url_destino = obter_url_hub_por_categoria(noticia.get("categoria", "Tecnologia"))
        payload = {
            "app_id": ONESIGNAL_APP_ID.strip(),
            "included_segments": ["Subscribed Users"],
            "headings": {"en": "🚨 URGENTE: " + titulo_curto, "pt": "🚨 URGENTE: " + titulo_curto},
            "contents": {"en": desc_pt[:110], "pt": desc_pt[:110]},
            "url": url_destino
        }
        headers = {"Authorization": f"Basic {ONESIGNAL_REST_KEY.strip()}", "Content-Type": "application/json"}
        r = requests.post("https://onesignal.com/api/v1/notifications", json=payload, headers=headers, timeout=10)
        if r.status_code == 200:
            print(f"Agente OneSignal: ✅ Push enviado para '{url_destino}'!")
            return True
    except Exception as e:
        print(f"Agente OneSignal Erro: {e}")
    return False

def publicar_no_telegram(noticia, caminho_video=None):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID or not noticia:
        return False
    try:
        titulo_pt = html.escape(garantir_portugues(noticia.get("title", ""))[:180])
        desc_pt = html.escape(limpar_html_rss(garantir_portugues(noticia.get("desc", "")))[:260])
        stamp = datetime.now(FUSO_BRASIL).strftime("%Y%m%d%H%M")
        url_hub = obter_url_hub_por_categoria(noticia.get("categoria", "Tecnologia"))
        link_track = f"{url_hub}?utm_source=telegram_vip&v={stamp}"

        texto_alerta = (
            f"🚨 <b>[URGENTE] Acabou de sair no Terminal:</b>\n\n"
            f"🔥 <b>{titulo_pt}</b>\n\n"
            f"💡 <i>{desc_pt}</i>\n\n"
            f"👉 <b>Acesse o Hub Oficial da Editoria:</b>\n"
            f"🔗 {link_track}\n\n"
            f"💎 <a href=\"{LINK_KIWIFY_1}\">Acessar Área VIP: Super Profissional &amp; Alta Performance</a>\n"
            f"🤖 <a href=\"{LINK_KIWIFY_2}\">Conhecer LUMI — Ofertas com IA</a>"
        )

        if caminho_video and os.path.exists(caminho_video):
            try:
                url_vid = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendVideo"
                with open(caminho_video, "rb") as f_v:
                    files = {"video": ("noticia_urgente.mp4", f_v, "video/mp4")}
                    data_v = {
                        "chat_id": TELEGRAM_CHAT_ID.strip(),
                        "caption": texto_alerta,
                        "parse_mode": "HTML",
                        "supports_streaming": "true"
                    }
                    r_v = requests.post(url_vid, data=data_v, files=files, timeout=90)
                if r_v.status_code == 200:
                    print(f"Agente Telegram: ✅ VÍDEO NATIVO 9:16 enviado com link roteado ({url_hub})!")
                    return True
                else:
                    print(f"Aviso Vídeo Telegram ({r_v.status_code}): {r_v.text}")
            except Exception as e_vid:
                print(f"Aviso envio de vídeo Telegram: {e_vid}")

        url_msg = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        payload = {"chat_id": TELEGRAM_CHAT_ID.strip(), "text": texto_alerta, "parse_mode": "HTML", "disable_web_page_preview": False}
        r = requests.post(url_msg, json=payload, timeout=15)
        if r.status_code == 200:
            print("Agente Telegram: ✅ Alerta em texto enviado com sucesso!")
            return True
    except Exception as e:
        print(f"Agente Telegram Erro: {e}")
    return False

def gerar_copy_persuasiva_meta(noticia):
    titulo = garantir_portugues(noticia.get("title", ""))
    resumo = limpar_html_rss(garantir_portugues(noticia.get("desc", "")))
    url_hub = obter_url_hub_por_categoria(noticia.get("categoria", "Tecnologia"))
    cta_padrao = (
        f"\n\n👉 ACESSE A COBERTURA COMPLETA NESTA EDITORIA:\n"
        f"🔗 {url_hub}\n\n"
        f"🛑 O detalhe mais importante acabou de ser atualizado no nosso Terminal Oficial!\n\n"
        f"👇 Clique no link acima ou comente 'LINK', 'QUERO' ou 'VIP' que te envio o acesso + uma Ferramenta Secreta direto no seu Direct! 🚀"
    )
    if not OPENAI_API_KEY:
        return f"🚨 URGENTE: {titulo}!\n\n{resumo}{cta_padrao}"
    try:
        url = "https://api.openai.com/v1/chat/completions"
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {OPENAI_API_KEY}"}
        prompt = (
            f"Notícia: {titulo}. Resumo: {resumo}.\n"
            f"Link Específico da Categoria: {url_hub}\n\n"
            "Crie uma legenda em Português do Brasil (PT-BR) altamente magnética para o Facebook seguindo esta estrutura exata e sem cortar frases no meio:\n"
            "1. GANCHO EXPLOSIVO com emojis na primeira linha (1 frase completa).\n"
            f"2. LOGO ABAIXO DO GANCHO, coloque: 👉 Leia completo no portal: {url_hub}\n"
            "3. CURIOSIDADE (2 frases curtas e completas de até 260 caracteres no total): Contextualize o impacto da notícia sem jamais deixar palavras pela metade.\n"
            f"4. FECHAMENTO: Convide a clicar no link ({url_hub}) e peça para comentarem 'LINK' ou 'VIP' para receberem nossa ferramenta recomendada."
        )
        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": "Você é um copywriter brasileiro sênior. Escreva 100% em Português do Brasil e nunca deixe frases incompletas."},
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 240,
            "temperature": 0.7
        }
        r = requests.post(url, headers=headers, json=payload, timeout=10)
        if r.status_code == 200:
            copy_ia = r.json()["choices"][0]["message"]["content"].strip().replace('"', '')
            if url_hub not in copy_ia:
                copy_ia += f"\n\n👉 Acesse a matéria completa aqui: {url_hub}"
            return copy_ia
    except:
        pass
    return f"🚨 URGENTE: {titulo}!\n\n{resumo}{cta_padrao}"

def obter_credenciais_pagina(token_inicial):
    try:
        url_acc = "https://graph.facebook.com/v20.0/me/accounts"
        r = requests.get(url_acc, params={"access_token": token_inicial}, timeout=10)
        if r.status_code == 200:
            dados = r.json().get("data", [])
            if len(dados) > 0:
                pagina = dados[0]
                return pagina.get("id"), pagina.get("access_token", token_inicial)
    except:
        pass
    return (META_PAGE_ID if META_PAGE_ID else "me"), token_inicial

def escolher_noticia_inedita(lista_noticias):
    historico = []
    if os.path.exists(ARQUIVO_MEMORIA_META):
        try:
            with open(ARQUIVO_MEMORIA_META, "r", encoding="utf-8") as f:
                historico = [linha.strip().lower() for linha in f.readlines() if linha.strip()]
        except:
            pass
    for n in lista_noticias:
        tit = n.get("title", "").strip().lower()
        if tit and tit not in historico:
            return n
    return lista_noticias[0]

def salvar_memoria_meta(titulo):
    try:
        historico = []
        if os.path.exists(ARQUIVO_MEMORIA_META):
            with open(ARQUIVO_MEMORIA_META, "r", encoding="utf-8") as f:
                historico = [linha.strip() for linha in f.readlines() if linha.strip()]
        if titulo.strip() not in historico:
            historico.append(titulo.strip())
        historico = historico[-25:]
        with open(ARQUIVO_MEMORIA_META, "w", encoding="utf-8") as f:
            f.write("\n".join(historico))
    except:
        pass

def publicar_no_facebook(noticia, caminho_video=None):
    if not META_ACCESS_TOKEN or not noticia:
        print("Agente Meta: META_ACCESS_TOKEN ausente nos Secrets. Pulando.")
        return False

    alvo_id, token_pagina = obter_credenciais_pagina(META_ACCESS_TOKEN)
    mensagem = gerar_copy_persuasiva_meta(noticia)
    url_hub = obter_url_hub_por_categoria(noticia.get("categoria", "Tecnologia"))
    alvos_tentativa = [alvo_id]
    if "me" not in alvos_tentativa:
        alvos_tentativa.append("me")

    if caminho_video and os.path.exists(caminho_video):
        for alvo in alvos_tentativa:
            try:
                url_video = f"https://graph-video.facebook.com/v20.0/{alvo}/videos"
                with open(caminho_video, "rb") as f_vid:
                    files = {"source": ("noticia_urgente.mp4", f_vid, "video/mp4")}
                    data_vid = {
                        "title": garantir_portugues(noticia.get("title", "Plantão TechNews PRO"))[:95],
                        "description": mensagem,
                        "access_token": token_pagina
                    }
                    r_vid = requests.post(url_video, data=data_vid, files=files, timeout=90)
                if r_vid.status_code == 200:
                    vid_id = r_vid.json().get("id")
                    salvar_memoria_meta(noticia.get("title", ""))
                    print(f"Agente Meta: ✅ VÍDEO SPLIT-SCREEN 9:16 publicado via '{alvo}'! ID: {vid_id}")
                    try:
                        requests.post(
                            f"https://graph.facebook.com/v20.0/{vid_id}/comments",
                            data={"message": f"📖 Leia a cobertura completa desta editoria aqui: {url_hub}\n💎 Conheça também nossa Área VIP: {LINK_KIWIFY_1}", "access_token": token_pagina},
                            timeout=10
                        )
                    except:
                        pass
                    return True
                else:
                    print(f"Aviso Upload Vídeo Meta ({r_vid.status_code}): {r_vid.text}")
            except Exception as e:
                print(f"Erro tentativa de vídeo Meta: {e}")

    stamp = datetime.now(FUSO_BRASIL).strftime("%Y%m%d%H%M")
    link_com_cache_buster = f"{url_hub}?v={stamp}"

    for alvo in alvos_tentativa:
        try:
            url_feed = f"https://graph.facebook.com/v20.0/{alvo}/feed"
            payload_feed = {"message": mensagem, "link": link_com_cache_buster, "access_token": token_pagina}
            r_feed = requests.post(url_feed, data=payload_feed, timeout=15)
            if r_feed.status_code == 200:
                salvar_memoria_meta(noticia.get("title", ""))
                print(f"Agente Meta: ✅ Card de Link Roteado ({url_hub}) publicado via '{alvo}'!")
                return True
        except:
            pass

    img_url = noticia.get("img", "")
    if img_url and img_url.startswith("http"):
        for alvo in alvos_tentativa:
            try:
                url_photo = f"https://graph.facebook.com/v20.0/{alvo}/photos"
                r_photo = requests.post(url_photo, data={"url": img_url, "caption": mensagem, "access_token": token_pagina}, timeout=15)
                if r_photo.status_code == 200:
                    salvar_memoria_meta(noticia.get("title", ""))
                    print(f"Agente Meta: ✅ Post com IMAGEM + Link publicado via '{alvo}'!")
                    return True
            except:
                pass
    return False

def disparar_redes_omnichannel(noticia):
    noticia["title"] = garantir_portugues(noticia.get("title", ""))
    noticia["desc"] = limpar_html_rss(garantir_portugues(noticia.get("desc", "")))
    caminho_video = gerar_video_reel_noticia(noticia)
    publicar_no_facebook(noticia, caminho_video)
    publicar_no_telegram(noticia, caminho_video)
    disparar_onesignal_push(noticia)
    limpar_arquivos_temporarios_midia()

# ==============================================================================
# INGESTÃO HÍBRIDA: RSS MASSA (POLÍTICA/FAMOSOS/ESPORTES) + NEWSDATA.IO + APIS
# ==============================================================================
PALAVRAS_BLOQUEADAS = [
    "pornô", "porno", "sexo explícito", "onlyfans", "acompanhantes", "cassino ilegal",
    "vinagre", "limpar janela", "faxina caseira", "horóscopo do dia"
]

def noticia_segura_adsterra(titulo, desc=""):
    texto = f"{titulo} {desc}".lower()
    return not any(b in texto for b in PALAVRAS_BLOQUEADAS)

def classificar_noticia(titulo, categoria_padrao="Tecnologia"):
    t = titulo.lower()
    if any(k in t for k in ["lula", "bolsonaro", "stf", "senado", "câmara", "congresso", "ministro", "governo", "eleição", "prefeito", "deputado", "pec ", "planalto"]):
        return "🏛️ Política"
    elif any(k in t for k in ["famoso", "celebridade", "bbb", "atriz", "ator", "cantor", "influenciador", "separação", "namoro", "fofoca", "reality", "virginia"]):
        return "⭐ Famosos"
    elif any(k in t for k in ["futebol", "brasileirão", "flamengo", "palmeiras", "corinthians", "são paulo", "botafogo", "vasco", "grêmio", "libertadores", "seleção", "gol "]):
        return "⚽ Esportes"
    elif any(k in t for k in ["finança", "banco", "mercado", "ação", "investimento", "startup", "economia", "negócio", "dólar", "cripto", "bitcoin", "ibge", "cnpj", "receita federal", "imposto", "pib"]):
        return "Finanças"
    elif any(k in t for k in ["espaço", "nasa", "satélite", "ciência", "física", "astronomia", "foguete", "órbita"]):
        return "Ciência"
    return categoria_padrao

def url_imagem_valida_e_limpa(url_cand):
    if not url_cand or not url_cand.startswith("http"):
        return False
    u = url_cand.lower()
    termos_lixo = ["1x1", "pixel", "avatar", "emoji", "s.w.org", "gravatar", "icon", "logo", ".svg", ".gif"]
    if any(t in u for t in termos_lixo):
        return False
    return True

def extrair_imagem_item_rss(item_xml, texto_bruto_html, fallback_img):
    if item_xml is not None:
        for elem in item_xml.iter():
            tag_l = elem.tag.lower()
            if "enclosure" in tag_l or "content" in tag_l or "thumbnail" in tag_l:
                url_cand = (elem.attrib.get("url") or elem.attrib.get("href") or "").strip()
                tipo_mime = (elem.attrib.get("type") or "").lower()
                if url_imagem_valida_e_limpa(url_cand):
                    if "image" in tipo_mime or any(ext in url_cand.lower() for ext in [".jpg", ".jpeg", ".png", ".webp", "imguol", "metropoles", "gazetaesportiva", "wp-content"]):
                        return url_cand
    for m in re.finditer(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', texto_bruto_html or "", re.IGNORECASE):
        url_cand = m.group(1).strip()
        if url_imagem_valida_e_limpa(url_cand):
            return url_cand
    return fallback_img

def fetch_rss_massa():
    feeds = [
        {"url": "https://www.metropoles.com/brasil/politica-brasil/feed", "source": "Metrópoles Política", "cat": "🏛️ Política", "fallback_img": IMAGENS_FALLBACK_CATEGORIA["🏛️ Política"]},
        {"url": "https://www.metropoles.com/colunas/leo-dias/feed", "source": "Coluna Famosos", "cat": "⭐ Famosos", "fallback_img": IMAGENS_FALLBACK_CATEGORIA["⭐ Famosos"]},
        {"url": "https://rss.uol.com.br/feed/splash.xml", "source": "UOL Splash", "cat": "⭐ Famosos", "fallback_img": "https://images.unsplash.com/photo-1492684223066-81342ee5ff30?auto=format&fit=crop&w=1200&q=85"},
        {"url": "https://www.gazetaesportiva.com/feed/", "source": "Gazeta Esportiva", "cat": "⚽ Esportes", "fallback_img": IMAGENS_FALLBACK_CATEGORIA["⚽ Esportes"]}
    ]
    noticias = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0"}
    for f_cfg in feeds:
        try:
            r = requests.get(f_cfg["url"], headers=headers, timeout=8)
            if r.status_code == 200:
                conteudo_xml = r.content.strip()
                root = ET.fromstring(conteudo_xml)
                for item in root.findall(".//item")[:5]:
                    tit_el = item.find("title")
                    link_el = item.find("link")
                    desc_el = item.find("description")
                    pub_el = item.find("pubDate")
                    data_pub = (pub_el.text or "").strip() if pub_el is not None else ""
                    titulo = (tit_el.text or "").strip() if tit_el is not None else ""
                    link = (link_el.text or "#").strip() if link_el is not None else "#"
                    desc_html = (desc_el.text or "") if desc_el is not None else ""
                    for child in item:
                        if "encoded" in child.tag.lower() and child.text:
                            desc_html += " " + child.text

                    desc_limpa = limpar_html_rss(desc_html) or "Confira todos os bastidores e detalhes atualizados na matéria completa."
                    if titulo and noticia_segura_adsterra(titulo, desc_limpa):
                        img_url = extrair_imagem_item_rss(item, desc_html, f_cfg["fallback_img"])
                        noticias.append({
                            "title": titulo,
                            "desc": desc_limpa,
                            "img": img_url,
                            "url": link,
                            "source": f_cfg["source"],
                            "date": data_pub or "Hoje",
                            "categoria": f_cfg["cat"]
                        })
        except Exception as e:
            print(f"Aviso RSS ({f_cfg['source']}): {e}")
    return noticias

def fetch_newsdata_rotativo():
    noticias = []
    if not NEWSDATA_API_KEY:
        return noticias
    termos_quentes = ["inteligência artificial", "mercado financeiro", "bitcoin", "tecnologia", "economia", "startups"]
    indice_ciclo = (datetime.now(FUSO_BRASIL).hour // 6) % len(termos_quentes)
    termo_atual = termos_quentes[indice_ciclo]
    try:
        url = "https://newsdata.io/api/1/news"
        params = {"apikey": NEWSDATA_API_KEY.strip(), "country": "br", "language": "pt", "q": termo_atual}
        r = requests.get(url, params=params, timeout=8)
        if r.status_code == 200:
            for item in r.json().get("results", [])[:6]:
                titulo = item.get("title") or ""
                desc = item.get("description") or "Leia a cobertura completa e os desdobramentos no portal."
                if titulo and noticia_segura_adsterra(titulo, desc):
                    cat_det = classificar_noticia(titulo)
                    noticias.append({
                        "title": titulo,
                        "desc": limpar_html_rss(desc),
                        "img": item.get("image_url") or IMAGENS_FALLBACK_CATEGORIA.get(cat_det, IMAGENS_FALLBACK_CATEGORIA["Tecnologia"]),
                        "url": item.get("link", "#"),
                        "source": item.get("source_id", "Radar Brasil").upper(),
                        "date": (item.get("pubDate") or "Hoje")[:10],
                        "categoria": cat_det
                    })
    except Exception:
        pass
    return noticias

def fetch_ibge_noticias():
    noticias = []
    try:
        r = requests.get("https://servicodados.ibge.gov.br/api/v3/noticias/?qtd=5", timeout=8)
        if r.status_code == 200:
            for item in r.json().get("items", []):
                titulo = item.get("titulo", "")
                desc = limpar_html_rss(item.get("introducao", "Confira os dados completos divulgados pelo portal oficial."))
                if not noticia_segura_adsterra(titulo, desc):
                    continue
                img_url = IMAGENS_FALLBACK_CATEGORIA["Finanças"]
                try:
                    imagens_json = json.loads(item.get("imagens", "{}"))
                    if imagens_json.get("image_intro"):
                        img_url = "https://agenciadenoticias.ibge.gov.br/" + imagens_json["image_intro"]
                except:
                    pass
                noticias.append({
                    "title": titulo, "desc": desc, "img": img_url,
                    "url": item.get("link", "#"), "source": "IBGE Oficial",
                    "date": item.get("data_publicacao", "Hoje")[:10], "categoria": classificar_noticia(titulo, "Finanças")
                })
    except:
        pass
    return noticias

def fetch_devto_pt():
    noticias = []
    try:
        r = requests.get("https://dev.to/api/articles?tag=portuguese&per_page=6", headers={'User-Agent': 'Mozilla/5.0'}, timeout=8)
        if r.status_code == 200:
            for item in r.json():
                titulo = garantir_portugues(item.get("title", ""))
                desc = limpar_html_rss(garantir_portugues(item.get("description") or "Artigo técnico sobre tecnologia e desenvolvimento."))
                if not noticia_segura_adsterra(titulo, desc):
                    continue
                noticias.append({
                    "title": titulo, "desc": desc,
                    "img": item.get("cover_image") or item.get("social_image") or IMAGENS_FALLBACK_CATEGORIA["Tecnologia"],
                    "url": item.get("url", "#"), "source": "Dev.to Brasil",
                    "date": item.get("readable_publish_date", "Recente"), "categoria": "Tecnologia"
                })
    except:
        pass
    return noticias

def fetch_spaceflight_news():
    noticias = []
    try:
        r = requests.get("https://api.spaceflightnewsapi.net/v4/articles/?limit=4", timeout=8)
        if r.status_code == 200:
            for item in r.json().get("results", []):
                titulo_pt = garantir_portugues(item.get("title", ""))
                desc_pt = limpar_html_rss(garantir_portugues(item.get("summary", "")))
                noticias.append({
                    "title": titulo_pt, "desc": desc_pt,
                    "img": item.get("image_url") or IMAGENS_FALLBACK_CATEGORIA["Ciência"],
                    "url": item.get("url", "#"), "source": "SpaceTech",
                    "date": item.get("published_at", "")[:10], "categoria": "Ciência"
                })
    except:
        pass
    return noticias

def fetch_newsapi():
    noticias = []
    if not NEWS_API_KEY:
        return noticias
    try:
        query = '("inteligencia artificial" OR tecnologia OR economia OR bitcoin OR startups OR ciencia)'
        url = f"https://newsapi.org/v2/everything?q={query}&language=pt&sortBy=publishedAt&pageSize=10&apiKey={NEWS_API_KEY}"
        r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=8)
        if r.status_code == 200:
            for item in r.json().get("articles", []):
                titulo = garantir_portugues(item.get("title") or "")
                desc = limpar_html_rss(garantir_portugues(item.get("description") or "Clique para ler a matéria completa na fonte oficial."))
                if titulo and titulo != "[Removed]" and noticia_segura_adsterra(titulo, desc):
                    cat_det = classificar_noticia(titulo)
                    noticias.append({
                        "title": titulo, "desc": desc,
                        "img": item.get("urlToImage") or IMAGENS_FALLBACK_CATEGORIA.get(cat_det, IMAGENS_FALLBACK_CATEGORIA["Tecnologia"]),
                        "url": item.get("url", "#"), "source": item.get("source", {}).get("name", "TechPress"),
                        "date": item.get("publishedAt", "")[:10], "categoria": cat_det
                    })
    except:
        pass
    return noticias

FALLBACK_NEWS = [
    {
        "title": "Inteligência Artificial Generativa redefine o mercado de tecnologia e cria novas profissões em alta",
        "desc": "Grandes corporações aceleram a adoção de agentes autônomos para otimizar processos e escalar produtos digitais.",
        "img": IMAGENS_FALLBACK_CATEGORIA["Tecnologia"],
        "url": "https://news.google.com", "source": "Destaque IA", "date": "Hoje", "categoria": "Tecnologia"
    },
    {
        "title": "Mercado Financeiro: Algoritmos preditivos e ativos digitais ganham espaço nas carteiras institucionais",
        "desc": "Analistas apontam crescimento acelerado na integração entre ferramentas de IA e gestão de patrimônio.",
        "img": IMAGENS_FALLBACK_CATEGORIA["Finanças"],
        "url": "https://news.google.com", "source": "Radar Mercado", "date": "Hoje", "categoria": "Finanças"
    }
]

def deduplicar_noticias(lista):
    vistos = set()
    unicas = []
    for n in lista:
        chave = n.get("title", "").strip().lower()
        if chave and chave not in vistos:
            vistos.add(chave)
            unicas.append(n)
    return unicas

# ==============================================================================
# GERAÇÃO DE RSS FEED, HUB IA 3D (THREE.JS NEURON TOUCH), CALCULADORA E CLUSTERS
# ==============================================================================
def gerar_rss(noticias):
    xml = f"""<?xml version="1.0" encoding="UTF-8" ?>
<rss version="2.0">
<channel>
  <title>TechNews PRO | Terminal de Inteligência Artificial, Finanças e Inovação</title>
  <link>{URL_PORTAL_OFICIAL}</link>
  <description>Notícias em tempo real sobre Inteligência Artificial, Tecnologia, Mercado Financeiro, Esportes e Política.</description>
  <language>pt-BR</language>
"""
    for n in noticias[:20]:
        xml += f"""  <item>
    <title>{html.escape(n.get('title', ''))}</title>
    <link>{html.escape(n.get('url', URL_PORTAL_OFICIAL))}</link>
    <description>{html.escape(n.get('desc', ''))}</description>
  </item>\n"""
    xml += "</channel>\n</rss>"
    with open("feed.xml", "w", encoding="utf-8") as f:
        f.write(xml)

def gerar_hub_ia(todas_noticias, dados_cot, cotacoes_html, data_fmt, data_iso, ano_fmt, lista_faqs, faq_section_html):
    cards_ia = ""
    noticias_ia = [n for n in todas_noticias if n.get("categoria") == "Tecnologia" or "ia" in n.get("title", "").lower()]
    if not noticias_ia:
        noticias_ia = todas_noticias[:6]

    for art in noticias_ia[:8]:
        cards_ia += f"""
        <article style="background:rgba(17,25,40,0.86); backdrop-filter:blur(10px); border:1px solid rgba(0,242,254,0.18); border-radius:14px; overflow:hidden; display:flex; flex-direction:column; position:relative; z-index:2;">
            <img src="{art['img']}" alt="{html.escape(art['title'])}" referrerpolicy="no-referrer" style="width:100%; height:190px; object-fit:cover;" onerror="this.src='https://images.unsplash.com/photo-1677442136019-21780ecad995?auto=format&fit=crop&w=1200&q=85'">
            <div style="padding:1.3rem; display:flex; flex-direction:column; flex-grow:1;">
                <span style="font-size:0.72rem; color:#00f2fe; font-weight:800; text-transform:uppercase;">{art['source']} • {art['date']}</span>
                <h3 style="font-size:1.1rem; margin:0.5rem 0 0.8rem 0; color:#f8fafc;">{art['title']}</h3>
                <p style="font-size:0.86rem; color:#cbd5e1; margin-bottom:1.2rem; flex-grow:1;">{aplicar_teia_seo_estatico(art['desc'])}</p>
                <a href="{art['url']}" target="_blank" rel="noopener noreferrer" style="background:linear-gradient(135deg,#ef4444,#b91c1c); color:#fff; text-align:center; padding:0.65rem; border-radius:8px; font-weight:700; font-size:0.82rem; text-decoration:none;">Ler Relatório Completo &rarr;</a>
            </div>
        </article>
        """

    destaque_ia = noticias_ia[0] if noticias_ia else todas_noticias[0]
    og_ia_title = destaque_ia["title"].replace('"', '&quot;')
    og_ia_img = destaque_ia.get("img", IMAGENS_FALLBACK_CATEGORIA["Tecnologia"])
    schema_ld_ia = gerar_schema_json_ld(destaque_ia, dados_cot, data_iso, lista_faqs, f"{URL_PORTAL_OFICIAL}inteligencia-artificial.html", "Hub de Inteligência Artificial 3D | TechNews PRO")

    html_hub = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="referrer" content="no-referrer">
    <meta name="description" content="Hub Oficial 3D de Inteligência Artificial: Guia definitivo, ferramentas generativas, automação e notícias em tempo real sobre IA.">
    <meta name="robots" content="max-image-preview:large, index, follow">
    <link rel="canonical" href="{URL_PORTAL_OFICIAL}inteligencia-artificial.html">
    <meta property="og:title" content="{og_ia_title}">
    <meta property="og:description" content="Explore relatórios sobre Inteligência Artificial, LLMs, automação de negócios e ferramentas generativas.">
    <meta property="og:image" content="{og_ia_img}">
    <meta property="og:url" content="{URL_PORTAL_OFICIAL}inteligencia-artificial.html">
    <meta property="og:type" content="website">
    <title>Inteligência Artificial (Hub 3D WebGL) | Guia, Ferramentas &amp; Notícias | TechNews PRO</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js" defer></script>
    {schema_ld_ia}
    <style>
        :root {{ --card-bg: rgba(17, 25, 40, 0.88); --border: rgba(255, 255, 255, 0.12); --neon: #00f2fe; --text-muted: #cbd5e1; }}
        * {{ box-sizing: border-box; }}
        body {{ background:#050811; color:#f8fafc; font-family:'Inter',sans-serif; margin:0; line-height:1.65; overflow-x:hidden; position:relative; touch-action: manipulation; }}
        #neural-webgl-canvas {{ position:fixed; top:0; left:0; width:100vw; height:100vh; z-index:0; pointer-events:none; opacity:0.88; }}
        .ticker {{ position:relative; z-index:2; background:rgba(3,6,12,0.9); padding:0.5rem 4%; font-size:0.78rem; font-family:'JetBrains Mono',monospace; border-bottom:1px solid rgba(255,255,255,0.08); display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; }}
        .up {{ color:#10b981; font-weight:700; }} .down {{ color:#ef4444; font-weight:700; }}
        header {{ position:relative; z-index:2; background:rgba(15,23,42,0.82); backdrop-filter:blur(14px); padding:1rem 4%; border-bottom:1px solid rgba(255,255,255,0.08); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem; }}
        .container {{ position:relative; z-index:2; max-width:1360px; margin:2rem auto; padding:0 4%; }}
        .pillar-box {{ background:linear-gradient(145deg, rgba(15,23,42,0.88), rgba(7,11,20,0.92)); backdrop-filter:blur(12px); border:1px solid rgba(0,242,254,0.4); border-radius:18px; padding:clamp(1.3rem, 4vw, 2.5rem); margin-bottom:2.2rem; box-shadow:0 20px 50px rgba(0,0,0,0.5); }}
        .grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(280px, 1fr)); gap:1.5rem; }}
        .ad-top {{ position:relative; z-index:2; width:100%; overflow-x:auto; text-align:center; margin:1.2rem auto; padding:0 2%; }}
        footer {{ position:relative; z-index:2; background:#03060c; color:#64748b; text-align:center; padding:2.5rem 4%; margin-top:4rem; border-top:1px solid rgba(255,255,255,0.08); }}
    </style>
</head>
<body>
    <canvas id="neural-webgl-canvas"></canvas>

    <div class="ticker">
        <div style="overflow-x:auto; white-space:nowrap; max-width:100%;">{cotacoes_html}</div>
        <div>⚡ Atualizado: {data_fmt} (BRT)</div>
    </div>
    <header>
        <a href="index.html" style="font-size:1.6rem; font-weight:900; color:#fff; text-decoration:none;">TechNews<span style="color:#ef4444;">.PRO</span></a>
        <div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap;">
            <a href="index.html" style="color:#94a3b8; text-decoration:none; font-weight:700; font-size:0.85rem;">&larr; Radar Principal</a>
            <a href="dolar-hoje.html" style="color:#10b981; text-decoration:none; font-weight:700; font-size:0.85rem;">💵 Dólar Hoje</a>
            <a href="api/v1/noticias.json" target="_blank" style="color:#00f2fe; text-decoration:none; font-weight:700; font-size:0.85rem;">🔌 API JSON</a>
            <a href="{LINK_KIWIFY_1}" target="_blank" style="background:#ef4444; color:#fff; padding:0.5rem 1rem; border-radius:8px; font-weight:800; text-decoration:none; font-size:0.82rem;">💎 Área VIP</a>
        </div>
    </header>
    {barra_seguir_html()}

    <div class="ad-top">
        <script>atOptions={{'key':'06959dfe796ac17610a3027d9ede544f','format':'iframe','height':90,'width':728,'params':{{}}}};</script>
        <script src="https://bicea.org/22/06959dfe796ac17610a3027d9ede544f"></script>
    </div>

    <main class="container">
        <section class="pillar-box">
            <span style="background:linear-gradient(90deg,#3b82f6,#00f2fe); color:#03060c; padding:4px 12px; border-radius:20px; font-size:0.7rem; font-weight:900; text-transform:uppercase;">WebGL Procedural Neuron • Hub Oficial</span>
            <h1 style="font-size:clamp(1.5rem, 4vw, 2.3rem); margin:0.8rem 0; font-weight:900;">Inteligência Artificial em 2026: O Guia Central de Automação e Disrupção</h1>
            <p style="color:#cbd5e1; font-size:0.95rem; margin-bottom:1rem;">A <strong>Inteligência Artificial (IA)</strong> é a infraestrutura central da economia global. Mova o cursor no desktop ou deslize o dedo na tela do celular para interagir com o neurônio processual em néon renderizado em tempo real via WebGL.</p>
            <div style="display:flex; gap:10px; flex-wrap:wrap; margin-top:1.3rem;">
                <a href="{LINK_KIWIFY_2}" target="_blank" style="background:#ef4444; color:#fff; padding:0.7rem 1.2rem; border-radius:8px; font-weight:800; text-decoration:none; font-size:0.86rem;">🤖 Conhecer LUMI — Ofertas com IA &rarr;</a>
                <a href="{LINK_KIWIFY_3}" target="_blank" style="background:#3b82f6; color:#fff; padding:0.7rem 1.2rem; border-radius:8px; font-weight:800; text-decoration:none; font-size:0.86rem;">🔥 Método Posts Virais © &rarr;</a>
                <a href="{SMARTLINK_ADSTERRA}" target="_blank" style="background:rgba(255,255,255,0.08); color:#fff; padding:0.7rem 1.2rem; border-radius:8px; font-weight:700; text-decoration:none; font-size:0.86rem;">⚡ Recursos Patrocinados</a>
            </div>
        </section>

        <h2 style="font-size:1.3rem; margin-bottom:1.4rem; border-left:4px solid #00f2fe; padding-left:12px;">Últimas Notícias e Descobertas de Inteligência Artificial</h2>
        <div class="grid">{cards_ia}</div>

        {faq_section_html}
    </main>
    <footer>
        <p><strong>TechNews.PRO</strong> &copy; {ano_fmt} — Hub Interativo 3D de Autoridade em Inteligência Artificial.</p>
    </footer>

    <script>
        window.addEventListener('DOMContentLoaded', function() {{
            if (!window.THREE) return;
            const canvas = document.getElementById('neural-webgl-canvas');
            const scene = new THREE.Scene();
            const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 1000);
            camera.position.z = 34;

            const renderer = new THREE.WebGLRenderer({{ canvas: canvas, alpha: true, antialias: true }});
            renderer.setSize(window.innerWidth, window.innerHeight);
            renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

            const neuronGroup = new THREE.Group();
            scene.add(neuronGroup);

            function createDendritePath(start, dir, length, segments, jitter) {{
                const pts = [start.clone()];
                const curr = start.clone();
                const cDir = dir.clone().normalize();
                for (let i = 0; i < segments; i++) {{
                    cDir.x += (Math.random() - 0.5) * jitter;
                    cDir.y += (Math.random() - 0.5) * jitter;
                    cDir.z += (Math.random() - 0.5) * jitter;
                    cDir.normalize();
                    curr.add(cDir.clone().multiplyScalar(length / segments));
                    pts.push(curr.clone());
                }}
                return new THREE.CatmullRomCurve3(pts);
            }}

            const somaGeo = new THREE.SphereGeometry(2.2, 24, 24);
            const somaMat = new THREE.MeshBasicMaterial({{ color: 0x00f2fe, wireframe: true, transparent: true, opacity: 0.35 }});
            neuronGroup.add(new THREE.Mesh(somaGeo, somaMat));

            const palette = [0x00f2fe, 0xef4444, 0x10b981, 0x3b82f6];
            for (let b = 0; b < 28; b++) {{
                const dir = new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5);
                const curve = createDendritePath(new THREE.Vector3(0, 0, 0), dir, 18 + Math.random() * 10, 14, 0.55);
                const points = curve.getPoints(40);
                const lineGeo = new THREE.BufferGeometry().setFromPoints(points);
                const lineMat = new THREE.LineBasicMaterial({{
                    color: palette[b % palette.length],
                    transparent: true,
                    opacity: 0.55
                }});
                neuronGroup.add(new THREE.Line(lineGeo, lineMat));
            }}

            const particleCount = 180;
            const pGeo = new THREE.BufferGeometry();
            const positions = new Float32Array(particleCount * 3);
            for (let i = 0; i < particleCount * 3; i += 3) {{
                positions[i] = (Math.random() - 0.5) * 65;
                positions[i + 1] = (Math.random() - 0.5) * 65;
                positions[i + 2] = (Math.random() - 0.5) * 45;
            }}
            pGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
            const pMat = new THREE.PointsMaterial({{ size: 0.45, color: 0x00f2fe, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending }});
            const synapses = new THREE.Points(pGeo, pMat);
            scene.add(synapses);

            let pointerX = 0, pointerY = 0;
            function updatePointer(clientX, clientY) {{
                pointerX = (clientX / window.innerWidth - 0.5) * 2;
                pointerY = -(clientY / window.innerHeight - 0.5) * 2;
            }}
            window.addEventListener('mousemove', function(e) {{ updatePointer(e.clientX, e.clientY); }});
            window.addEventListener('touchmove', function(e) {{
                if (e.touches && e.touches.length > 0) {{
                    updatePointer(e.touches[0].clientX, e.touches[0].clientY);
                }}
            }}, {{ passive: true }});

            window.addEventListener('resize', function() {{
                camera.aspect = window.innerWidth / window.innerHeight;
                camera.updateProjectionMatrix();
                renderer.setSize(window.innerWidth, window.innerHeight);
            }});

            function animate() {{
                requestAnimationFrame(animate);
                if (document.hidden) return;
                neuronGroup.rotation.y += 0.0022;
                neuronGroup.rotation.x += (pointerY * 0.5 - neuronGroup.rotation.x) * 0.05;
                neuronGroup.position.x += (pointerX * 3.5 - neuronGroup.position.x) * 0.05;
                synapses.rotation.y -= 0.0012;
                renderer.render(scene, camera);
            }}
            animate();
        }});
    </script>
    <script data-cfasync="false" src="https://bicea.org/14/7843682dc41b2077e8d78d48efd6360a"></script>
</body>
</html>"""
    with open("inteligencia-artificial.html", "w", encoding="utf-8") as f:
        f.write(html_hub)

def gerar_pagina_cotacoes(dados_cot, cotacoes_html, data_fmt, data_iso, ano_fmt, lista_faqs, faq_section_html):
    usd = dados_cot["USDBRL"]
    eur = dados_cot["EURBRL"]
    btc = dados_cot["BTCBRL"]

    destaque_cot = {
        "title": f"Cotação Dólar ({usd['val']}), Euro ({eur['val']}) e Bitcoin ({btc['val']}) Hoje Ao Vivo",
        "desc": "Painel financeiro em tempo real e calculadora conversora instantânea de câmbio e criptoativos.",
        "img": IMAGENS_FALLBACK_CATEGORIA["Finanças"]
    }
    schema_ld_cot = gerar_schema_json_ld(destaque_cot, dados_cot, data_iso, lista_faqs, f"{URL_PORTAL_OFICIAL}cotacao-agora.html", "Calculadora e Cotação Dólar, Euro e Bitcoin | TechNews PRO")

    html_cot = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="description" content="Calculadora e Conversor de Dólar, Euro e Bitcoin hoje em tempo real. Dashboard financeiro gratuito para investidores e analistas.">
    <meta name="robots" content="max-image-preview:large, index, follow">
    <link rel="canonical" href="{URL_PORTAL_OFICIAL}cotacao-agora.html">
    <meta property="og:title" content="Cotação Dólar ({usd['val']}), Euro e Bitcoin Hoje Ao Vivo | TechNews PRO">
    <meta property="og:description" content="Painel em tempo real e calculadora conversora de Dólar, Euro e Bitcoin para Real.">
    <meta property="og:image" content="{IMAGENS_FALLBACK_CATEGORIA['Finanças']}">
    <meta property="og:url" content="{URL_PORTAL_OFICIAL}cotacao-agora.html">
    <meta property="og:type" content="website">
    <title>Calculadora e Cotação Dólar, Euro e Bitcoin Hoje Ao Vivo | TechNews PRO</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
    {schema_ld_cot}
    <style>
        :root {{ --card-bg: rgba(17, 25, 40, 0.88); --border: rgba(255, 255, 255, 0.12); --neon: #00f2fe; --text-muted: #cbd5e1; }}
        * {{ box-sizing: border-box; }}
        body {{ background:#070b14; color:#f8fafc; font-family:'Inter',sans-serif; margin:0; line-height:1.6; overflow-x:hidden; }}
        header {{ background:rgba(15,23,42,0.9); padding:1rem 4%; border-bottom:1px solid rgba(255,255,255,0.08); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem; }}
        .container {{ max-width:1200px; margin:2rem auto; padding:0 4%; }}
        .cards {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:1.5rem; margin:2rem 0; }}
        .card {{ background:linear-gradient(145deg, #111827, #03060c); border:1px solid rgba(255,255,255,0.1); border-radius:16px; padding:1.8rem; text-align:center; box-shadow:0 15px 30px rgba(0,0,0,0.4); }}
        .price {{ font-size:clamp(1.8rem, 5vw, 2.4rem); font-weight:900; font-family:'JetBrains Mono',monospace; margin:0.7rem 0; }}
        .up {{ color:#10b981; }} .down {{ color:#ef4444; }}
        .calc-box {{ background:linear-gradient(145deg, rgba(16,185,129,0.12), rgba(15,23,42,0.95)); border:1px solid rgba(16,185,129,0.4); border-radius:16px; padding:1.8rem; margin:2rem 0; }}
        .calc-grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:1rem; margin-top:1.2rem; }}
        .calc-input-group {{ display:flex; flex-direction:column; gap:6px; }}
        .calc-input-group label {{ font-size:0.78rem; color:#94a3b8; font-weight:700; }}
        .calc-input-group input {{ background:#03060c; border:1px solid rgba(255,255,255,0.18); color:#00f2fe; padding:0.8rem; border-radius:10px; font-size:1.05rem; font-family:'JetBrains Mono',monospace; font-weight:700; width:100%; }}
        .cite-box {{ background:rgba(17,25,40,0.9); border:1px dashed rgba(0,242,254,0.4); border-radius:14px; padding:1.5rem; margin-top:2rem; text-align:center; }}
        code {{ background:#03060c; color:#00f2fe; padding:8px 12px; border-radius:6px; display:inline-block; margin:10px 0; font-family:'JetBrains Mono',monospace; font-size:0.78rem; word-break:break-all; max-width:100%; }}
        .ad-top {{ width:100%; overflow-x:auto; text-align:center; margin:1.2rem auto; padding:0 2%; }}
        footer {{ background:#03060c; color:#64748b; text-align:center; padding:2.5rem 4%; margin-top:4rem; border-top:1px solid rgba(255,255,255,0.08); }}
    </style>
</head>
<body>
    <header>
        <a href="index.html" style="font-size:1.6rem; font-weight:900; color:#fff; text-decoration:none;">TechNews<span style="color:#ef4444;">.PRO</span></a>
        <div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap;">
            <a href="index.html" style="color:#94a3b8; text-decoration:none; font-weight:700; font-size:0.85rem;">&larr; Portal</a>
            <a href="dolar-hoje.html" style="color:#10b981; text-decoration:none; font-weight:700; font-size:0.85rem;">💵 Dólar Hoje</a>
            <a href="inteligencia-artificial.html" style="color:#00f2fe; text-decoration:none; font-weight:700; font-size:0.85rem;">🧠 Hub IA 3D</a>
            <a href="{LINK_KIWIFY_1}" target="_blank" style="background:#ef4444; color:#fff; padding:0.5rem 1rem; border-radius:8px; font-weight:800; text-decoration:none; font-size:0.82rem;">💎 Área VIP</a>
        </div>
    </header>
    {barra_seguir_html()}

    <div class="ad-top">
        <script>atOptions={{'key':'06959dfe796ac17610a3027d9ede544f','format':'iframe','height':90,'width':728,'params':{{}}}};</script>
        <script src="https://bicea.org/22/06959dfe796ac17610a3027d9ede544f"></script>
    </div>

    <main class="container">
        <div style="text-align:center; max-width:780px; margin:0 auto;">
            <span style="background:rgba(16,185,129,0.15); color:#10b981; border:1px solid #10b981; padding:4px 12px; border-radius:20px; font-size:0.72rem; font-weight:800;">🟢 TERMINAL FINANCEIRO &amp; CONVERSOR AO VIVO</span>
            <h1 style="font-size:clamp(1.6rem, 4vw, 2.5rem); margin:0.9rem 0 0.5rem 0; font-weight:900;">Cotação e Calculadora Hoje: Dólar, Euro e Bitcoin</h1>
            <p style="color:#94a3b8; font-size:0.94rem;">Painel interativo sincronizado via API oficial de câmbio e criptoativos. Última aferição: <strong>{data_fmt} (BRT)</strong>.</p>
        </div>

        <div class="cards">
            <div class="card">
                <div style="font-size:0.88rem; color:#94a3b8; font-weight:700;">{usd['nome']} (USD/BRL)</div>
                <div class="price">{usd['val']}</div>
                <div class="{usd['classe']}" style="font-weight:800;">Variação 24h: {usd['pct']}</div>
            </div>
            <div class="card">
                <div style="font-size:0.88rem; color:#94a3b8; font-weight:700;">{eur['nome']} (EUR/BRL)</div>
                <div class="price">{eur['val']}</div>
                <div class="{eur['classe']}" style="font-weight:800;">Variação 24h: {eur['pct']}</div>
            </div>
            <div class="card">
                <div style="font-size:0.88rem; color:#94a3b8; font-weight:700;">{btc['nome']} (BTC/BRL)</div>
                <div class="price">{btc['val']}</div>
                <div class="{btc['classe']}" style="font-weight:800;">Variação 24h: {btc['pct']}</div>
            </div>
        </div>

        <section class="calc-box">
            <h2 style="font-size:1.25rem; font-weight:900; margin-bottom:0.3rem;">⚡ Calculadora Conversora Instantânea (Câmbio &amp; Cripto)</h2>
            <p style="font-size:0.84rem; color:#94a3b8;">Digite qualquer valor em Reais (BRL) ou Dólares (USD) para converter automaticamente na cotação oficial do dia:</p>
            <div class="calc-grid">
                <div class="calc-input-group">
                    <label>🇧🇷 Valor em Reais (R$ BRL)</label>
                    <input type="number" id="in-brl" value="1000" step="any" oninput="converterDeBRL()">
                </div>
                <div class="calc-input-group">
                    <label>🇺🇸 Equivalente em Dólar ($ USD)</label>
                    <input type="number" id="in-usd" step="any" oninput="converterDeUSD()">
                </div>
                <div class="calc-input-group">
                    <label>🇪🇺 Equivalente em Euro (€ EUR)</label>
                    <input type="text" id="out-eur" readonly>
                </div>
                <div class="calc-input-group">
                    <label>₿ Equivalente em Bitcoin (BTC)</label>
                    <input type="text" id="out-btc" readonly>
                </div>
            </div>
        </section>

        {faq_section_html}

        <div class="cite-box">
            <h3 style="margin-bottom:0.4rem; font-size:1.05rem;">🔗 API Pública Gratuita &amp; Código de Citação para Desenvolvedores</h3>
            <p style="color:#94a3b8; font-size:0.85rem;">Consuma nosso endpoint JSON gratuito com cache-buster (<code>fetch('{URL_PORTAL_OFICIAL}api/v1/noticias.json?v=' + Date.now())</code>) ou incorpore o código abaixo:</p>
            <code id="embed-code">&lt;a href="{URL_PORTAL_OFICIAL}cotacao-agora.html" target="_blank"&gt;Fonte: Terminal de Cotações &amp; API TechNews PRO&lt;/a&gt;</code>
            <br>
            <button onclick="navigator.clipboard.writeText(document.getElementById('embed-code').innerText); this.innerText='✅ Código Copiado!';" style="margin-top:8px; background:#3b82f6; color:#fff; border:none; padding:0.55rem 1.2rem; border-radius:6px; font-weight:700; cursor:pointer;">📋 Copiar Link de Citação</button>
        </div>
    </main>
    <footer>
        <p><strong>TechNews.PRO</strong> &copy; {ano_fmt} — Dados fornecidos para fins informativos e jornalísticos.</p>
    </footer>
    <script>
        const taxaUSD = {usd['raw']};
        const taxaEUR = {eur['raw']};
        const taxaBTC = {btc['raw']};

        function converterDeBRL() {{
            const brl = parseFloat(document.getElementById('in-brl').value) || 0;
            document.getElementById('in-usd').value = (brl / taxaUSD).toFixed(2);
            document.getElementById('out-eur').value = "€ " + (brl / taxaEUR).toFixed(2);
            document.getElementById('out-btc').value = (brl / taxaBTC).toFixed(6) + " BTC";
        }}
        function converterDeUSD() {{
            const usdVal = parseFloat(document.getElementById('in-usd').value) || 0;
            const brl = usdVal * taxaUSD;
            document.getElementById('in-brl').value = brl.toFixed(2);
            document.getElementById('out-eur').value = "€ " + (brl / taxaEUR).toFixed(2);
            document.getElementById('out-btc').value = (brl / taxaBTC).toFixed(6) + " BTC";
        }}
        converterDeBRL();
    </script>
    <script data-cfasync="false" src="https://bicea.org/14/7843682dc41b2077e8d78d48efd6360a"></script>
</body>
</html>"""
    with open("cotacao-agora.html", "w", encoding="utf-8") as f:
        f.write(html_cot)

# ==============================================================================
# SILOS DE AUTORIDADE & CLUSTERS (BITCOIN, CHATGPT, STARTUPS, POLÍTICA, FAMOSOS)
# ==============================================================================
TAGS_SEO_DINAMICAS = {
    "bitcoin": {
        "titulo": "Radar Bitcoin & Criptomoedas Hoje: Análises e Mercado",
        "desc": "Acompanhe as últimas notícias, análises on-chain e movimentações sobre Bitcoin, Ethereum e ativos digitais.",
        "kw": ["bitcoin", "cripto", "btc", "blockchain", "moeda", "dólar", "finança"],
        "cat_alvo": "Finanças"
    },
    "chatgpt": {
        "titulo": "Radar ChatGPT, OpenAI & LLMs Generativos",
        "desc": "Cobertura completa sobre atualizações do ChatGPT, OpenAI, agentes autônomos e novas ferramentas de IA.",
        "kw": ["chatgpt", "openai", "gpt", "ia", "inteligência", "algoritmo", "software"],
        "cat_alvo": "Tecnologia"
    },
    "startups": {
        "titulo": "Radar Startups, Fintechs & Negócios Digitais",
        "desc": "Inovação, rodadas de investimento, crescimento de fintechs e estratégias de negócios de alto impacto.",
        "kw": ["startup", "fintech", "negócio", "empresa", "mercado", "investimento", "tecnologia"],
        "cat_alvo": "Finanças"
    },
    "politica": {
        "titulo": "Radar Política Nacional: Brasília, Congresso e Bastidores",
        "desc": "Cobertura em tempo real dos bastidores de Brasília, STF, Congresso Nacional e impactos políticos na economia.",
        "kw": ["lula", "bolsonaro", "stf", "senado", "câmara", "congresso", "governo", "ministro", "política"],
        "cat_alvo": "🏛️ Política"
    },
    "famosos": {
        "titulo": "Giro dos Famosos: Celebridades, Bastidores e Entretenimento",
        "desc": "As últimas notícias sobre celebridades, televisão, reality shows e bastidores do mundo do entretenimento.",
        "kw": ["famoso", "celebridade", "bbb", "atriz", "ator", "cantor", "reality", "fofoca"],
        "cat_alvo": "⭐ Famosos"
    }
}

def gerar_paginas_programaticas(todas_noticias, dados_cot, data_fmt, data_iso, ano_fmt, lista_faqs):
    urls_geradas = []
    for slug, cfg in TAGS_SEO_DINAMICAS.items():
        filtradas = [
            n for n in todas_noticias
            if n.get("categoria") == cfg.get("cat_alvo") or any(k in n.get('title', '').lower() or k in n.get('desc', '').lower() for k in cfg['kw'])
        ]
        if not filtradas:
            filtradas = todas_noticias[:6]

        destaque_silo = filtradas[0] if filtradas else {"title": cfg["titulo"], "desc": cfg["desc"], "img": IMAGENS_FALLBACK_CATEGORIA.get(cfg.get("cat_alvo", "Tecnologia"), IMAGENS_FALLBACK_CATEGORIA["Tecnologia"])}
        og_cluster_title = destaque_silo["title"].replace('"', '&quot;')
        og_cluster_desc = destaque_silo["desc"].replace('"', '&quot;')
        og_cluster_img = destaque_silo.get("img", IMAGENS_FALLBACK_CATEGORIA.get(cfg.get("cat_alvo", "Tecnologia"), IMAGENS_FALLBACK_CATEGORIA["Tecnologia"]))

        schema_ld_silo = gerar_schema_json_ld(destaque_silo, dados_cot, data_iso, lista_faqs, f"{URL_PORTAL_OFICIAL}{slug}.html", f"{cfg['titulo']} | TechNews PRO")

        cards = ""
        for art in filtradas[:8]:
            cards += f"""
            <article style="background:rgba(17,25,40,0.88); border:1px solid rgba(255,255,255,0.08); border-radius:14px; overflow:hidden; display:flex; flex-direction:column;">
                <img src="{art['img']}" alt="{html.escape(art['title'])}" referrerpolicy="no-referrer" style="width:100%; height:185px; object-fit:cover;" onerror="this.src='https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=85'">
                <div style="padding:1.3rem; display:flex; flex-direction:column; flex-grow:1;">
                    <span style="font-size:0.72rem; color:#ef4444; font-weight:800;">{art['source']} • {art['date']}</span>
                    <h3 style="font-size:1.08rem; margin:0.5rem 0 0.8rem 0; color:#f8fafc;">{art['title']}</h3>
                    <p style="font-size:0.85rem; color:#94a3b8; margin-bottom:1.1rem; flex-grow:1;">{aplicar_teia_seo_estatico(art['desc'])}</p>
                    <a href="{art['url']}" target="_blank" rel="noopener noreferrer" style="background:#ef4444; color:#fff; text-align:center; padding:0.65rem; border-radius:8px; font-weight:700; font-size:0.82rem; text-decoration:none;">Ler Matéria Completa &rarr;</a>
                </div>
            </article>
            """

        html_cluster = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="referrer" content="no-referrer">
    <meta name="description" content="{cfg['desc']}">
    <meta name="robots" content="max-image-preview:large, index, follow">
    <link rel="canonical" href="{URL_PORTAL_OFICIAL}{slug}.html">
    <meta property="og:title" content="{og_cluster_title}">
    <meta property="og:description" content="{og_cluster_desc}">
    <meta property="og:image" content="{og_cluster_img}">
    <meta property="og:url" content="{URL_PORTAL_OFICIAL}{slug}.html">
    <meta property="og:type" content="website">
    <title>{cfg['titulo']} | TechNews PRO</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&display=swap" rel="stylesheet">
    {schema_ld_silo}
    <style>
        * {{ box-sizing: border-box; }}
        body {{ background:#070b14; color:#f8fafc; font-family:'Inter',sans-serif; margin:0; line-height:1.6; overflow-x:hidden; }}
        header {{ background:#0f172a; padding:1rem 4%; border-bottom:1px solid rgba(255,255,255,0.08); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:1rem; }}
        .container {{ max-width:1360px; margin:2rem auto; padding:0 4%; }}
        .grid {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(280px, 1fr)); gap:1.5rem; }}
        .ad-top {{ width:100%; overflow-x:auto; text-align:center; margin:1.2rem auto; padding:0 2%; }}
        footer {{ background:#03060c; color:#64748b; text-align:center; padding:2.5rem 4%; margin-top:4rem; border-top:1px solid rgba(255,255,255,0.08); }}
    </style>
</head>
<body>
    <header>
        <a href="index.html" style="font-size:1.6rem; font-weight:900; color:#fff; text-decoration:none;">TechNews<span style="color:#ef4444;">.PRO</span></a>
        <div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap;">
            <a href="index.html" style="color:#94a3b8; text-decoration:none; font-weight:700; font-size:0.85rem;">&larr; Terminal IA &amp; Mercado</a>
            <a href="inteligencia-artificial.html" style="color:#00f2fe; text-decoration:none; font-weight:700; font-size:0.85rem;">🧠 Hub IA 3D</a>
            <a href="dolar-hoje.html" style="color:#10b981; text-decoration:none; font-weight:700; font-size:0.85rem;">💵 Dólar Hoje</a>
            <a href="{LINK_KIWIFY_1}" target="_blank" style="background:#ef4444; color:#fff; padding:0.5rem 1rem; border-radius:8px; font-weight:800; text-decoration:none; font-size:0.82rem;">💎 Área VIP</a>
        </div>
    </header>
    {barra_seguir_html()}

    <div class="ad-top">
        <script>atOptions={{'key':'06959dfe796ac17610a3027d9ede544f','format':'iframe','height':90,'width':728,'params':{{}}}};</script>
        <script src="https://bicea.org/22/06959dfe796ac17610a3027d9ede544f"></script>
    </div>

    <main class="container">
        <h1 style="font-size:clamp(1.5rem, 4vw, 2.2rem); margin-bottom:0.5rem; border-left:5px solid #ef4444; padding-left:14px;">{cfg['titulo']}</h1>
        <p style="color:#94a3b8; margin-bottom:1.8rem; font-size:0.92rem;">{cfg['desc']} Atualizado em {data_fmt} (BRT).</p>
        <div class="grid">{cards}</div>
    </main>
    <footer>
        <p><strong>TechNews.PRO</strong> &copy; {ano_fmt} — Silo Vertical Automatizado.</p>
    </footer>
    <script data-cfasync="false" src="https://bicea.org/14/7843682dc41b2077e8d78d48efd6360a"></script>
</body>
</html>"""
        nome_arq = f"{slug}.html"
        with open(nome_arq, "w", encoding="utf-8") as f:
            f.write(html_cluster)
        urls_geradas.append(nome_arq)
    return urls_geradas

def gerar_sitemap_xml(urls_extras):
    hoje = datetime.now(FUSO_BRASIL).strftime("%Y-%m-%d")
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{URL_PORTAL_OFICIAL}</loc><lastmod>{hoje}</lastmod><changefreq>hourly</changefreq><priority>1.0</priority></url>
  <url><loc>{URL_PORTAL_OFICIAL}inteligencia-artificial.html</loc><lastmod>{hoje}</lastmod><changefreq>hourly</changefreq><priority>0.9</priority></url>
  <url><loc>{URL_PORTAL_OFICIAL}dolar-hoje.html</loc><lastmod>{hoje}</lastmod><changefreq>hourly</changefreq><priority>0.9</priority></url>
  <url><loc>{URL_PORTAL_OFICIAL}cotacao-agora.html</loc><lastmod>{hoje}</lastmod><changefreq>hourly</changefreq><priority>0.9</priority></url>
  <url><loc>{URL_PORTAL_OFICIAL}futebol.html</loc><lastmod>{hoje}</lastmod><changefreq>hourly</changefreq><priority>0.9</priority></url>
  <url><loc>{URL_PORTAL_OFICIAL}api/v1/noticias.json</loc><lastmod>{hoje}</lastmod><changefreq>hourly</changefreq><priority>0.8</priority></url>
  <url><loc>{URL_PORTAL_OFICIAL}feed.xml</loc><lastmod>{hoje}</lastmod><changefreq>hourly</changefreq><priority>0.8</priority></url>"""
    for u in urls_extras:
        xml += f"\n  <url><loc>{URL_PORTAL_OFICIAL}{u}</loc><lastmod>{hoje}</lastmod><changefreq>hourly</changefreq><priority>0.8</priority></url>"
    xml += "\n</urlset>"
    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write(xml)

def garantir_verificacao_google():
    with open(ARQUIVO_GOOGLE_VERIF, "w", encoding="utf-8") as f:
        f.write("google-site-verification: google28d5384ab7e71bf6.html")

# ==============================================================================
# FLUXO PRINCIPAL DE GERAÇÃO DO ECOSSISTEMA V10.4 MASTER AUDITADA
# ==============================================================================
def _slug_materia(titulo):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(titulo or "materia")).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()[:70].strip("-")
    return t or "materia"

def gerar_paginas_materias(todas_noticias, data_fmt):
    """Pagina propria por materia (URL unica): onde o clique do reel pousa."""
    os.makedirs("materia", exist_ok=True)
    urls = []
    for n in todas_noticias[:30]:
        slug = _slug_materia(n.get("title"))
        n["materia"] = f"materia/{slug}.html"
        url_materia = URL_PORTAL_OFICIAL + n["materia"]
        titulo = html.escape(str(n.get("title") or ""))
        desc = html.escape(str(n.get("desc") or ""))
        fonte = html.escape(str(n.get("source") or "Fonte original"))
        img = html.escape(str(n.get("img") or ""), quote=True)
        url_fonte = html.escape(str(n.get("url") or "#"), quote=True)
        zap = "https://api.whatsapp.com/send?text=" + urllib.parse.quote(titulo + " " + url_materia + "?utm_source=whatsapp&utm_medium=share")
        relacionadas = "".join(
            f'<li><a href="{html.escape(o.get("materia","#"), quote=True).split("/")[-1]}">{html.escape(str(o.get("title") or ""))}</a></li>'
            for o in todas_noticias[:6] if o is not n)
        schema = json.dumps({"@context": "https://schema.org", "@type": "NewsArticle",
            "headline": str(n.get("title") or ""), "description": str(n.get("desc") or "")[:200],
            "image": [str(n.get("img") or "")], "datePublished": str(n.get("date") or ""),
            "author": {"@type": "Organization", "name": "TechNews PRO"},
            "publisher": {"@type": "Organization", "name": "TechNews PRO"},
            "mainEntityOfPage": url_materia}, ensure_ascii=False)
        pagina = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo} | TechNews PRO</title>
<meta name="description" content="{desc[:160]}">
<link rel="canonical" href="{url_materia}">
<meta property="og:type" content="article"><meta property="og:title" content="{titulo}">
<meta property="og:description" content="{desc[:200]}"><meta property="og:image" content="{img}">
<meta property="og:url" content="{url_materia}">
<script type="application/ld+json">{schema}</script>{ga4_html()}
<style>body{{font-family:system-ui,sans-serif;margin:0;background:#0b1220;color:#e5e7eb}}main{{max-width:760px;margin:0 auto;padding:1.4rem 1.2rem 3rem}}h1{{line-height:1.18;font-size:clamp(1.7rem,5vw,2.6rem);letter-spacing:-.03em}}main p{{font-size:1.08rem;line-height:1.75}}img.capa{{width:100%;border-radius:14px}}a{{color:#38bdf8}}.meta{{color:#94a3b8;font-size:.9rem}}.btn{{display:inline-block;padding:.7rem 1.1rem;border-radius:999px;color:#fff;text-decoration:none;font-weight:800;margin:.3rem .3rem .3rem 0}}</style>
</head><body>{barra_seguir_html()}<main>
<p class="meta"><a href="../index.html">TechNews PRO</a> · {html.escape(str(n.get('categoria') or ''))} · Atualizado em {data_fmt}</p>
<h1>{titulo}</h1><img class="capa" src="{img}" alt="{titulo}">
<p>{desc}</p>
<p class="meta">Fonte: {fonte}. Resumo e curadoria TechNews PRO.</p>
<p><a class="btn" style="background:#b91c1c" href="{url_fonte}" target="_blank" rel="noopener noreferrer">Ler na fonte original</a>
<a class="btn" style="background:#25d366" href="{zap}" target="_blank" rel="noopener">Compartilhar no WhatsApp</a></p>
<h2>Continue lendo</h2><ul>{relacionadas}</ul>
</main></body></html>"""
        with open(os.path.join("materia", slug + ".html"), "w", encoding="utf-8") as f:
            f.write(pagina.replace('{{GA4}}', ga4_html()))
        urls.append(url_materia)
    return urls


# Paginas de vendas do funil (18/dez/2026) - botoes com checkout Kiwify real
# Paginas de vendas turbinadas (18/dez/2026): capas embutidas, CTA repetido+sticky, GA4/AdSense via ga4_html()
PAGINAS_VENDAS = {
    'kit-bolso-protegido.html': '<!DOCTYPE html><html lang="pt-BR" data-theme="dark"><head><meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1"><title>Kit Bolso Protegido 2027 — TechNews PRO</title>\n<meta name="description" content="Guia + planilha para organizar o dinheiro da casa, sair da dívida cara e montar reserva, traduzindo a notícia econômica em decisão prática. Sem promessa milagrosa: método de 15 minutos por semana."><meta property="og:title" content="Kit Bolso Protegido 2027"><meta property="og:description" content="Guia + planilha para organizar o dinheiro da casa, sair da dívida cara e montar reserva, traduzindo a notícia econômica em decisão prática. Sem promessa milagrosa: método de 15 minutos por semana.">\n{{GA4}}<style>\n*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:system-ui,-apple-system,Arial,sans-serif;background:#07070f;color:#f5f5f5}\n.topbar{background:linear-gradient(90deg,#b3001b,#5c000e);color:#fff;text-align:center;font-weight:900;letter-spacing:2px;padding:12px;font-size:14px;position:sticky;top:0;z-index:50}\n.topbar span{background:#fff;color:#b3001b;padding:2px 10px;border-radius:4px;margin-right:8px}\n.wrap{max-width:980px;margin:0 auto;padding:34px 20px 110px}\n.kicker{color:#ffd23f;font-weight:900;letter-spacing:3px;font-size:13px;text-align:center}\nh1{font-size:clamp(34px,6vw,56px);line-height:1.05;text-align:center;margin:14px 0;text-transform:uppercase}\nh1 em{color:#ff2233;font-style:normal}\n.sub{font-size:20px;line-height:1.55;color:#d8d8e6;text-align:center;max-width:760px;margin:0 auto}\n.hero{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:center;margin:36px 0}\n@media(max-width:720px){.hero{grid-template-columns:1fr}}\n.hero img{width:100%;border-radius:18px;border:3px solid #b3001b;box-shadow:0 0 60px rgba(179,0,27,.55)}\n.badges{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin:20px 0}\n.badge{background:#151528;border:1px solid #ffd23f;color:#ffd23f;font-weight:800;padding:8px 14px;border-radius:999px;font-size:14px}\nh2{font-size:clamp(26px,4vw,36px);margin:44px 0 14px;text-transform:uppercase}h2 em{color:#ffd23f;font-style:normal}\np,li{font-size:18px;line-height:1.6;color:#e8e8f2}\n.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin:20px 0}\n.card{background:linear-gradient(160deg,#181832,#101020);border:1px solid #33335a;border-top:4px solid #b3001b;border-radius:16px;padding:22px}\n.card h3{margin:0 0 8px;font-size:20px;color:#ffd23f}.card p{margin:0;font-size:16px}\n.check{list-style:none;padding:0}.check li{background:#12122a;border-left:5px solid #22c55e;border-radius:10px;padding:14px 16px;margin:10px 0}\n.check li:before{content:"✓ ";color:#22c55e;font-weight:900}\n.preco-card{background:linear-gradient(160deg,#2a0008,#151528);border:3px solid #ffd23f;border-radius:20px;padding:30px;text-align:center;margin:34px 0;box-shadow:0 0 50px rgba(255,210,63,.25)}\n.de{text-decoration:line-through;color:#999;font-size:22px}.preco{font-size:64px;font-weight:900;color:#ffd23f;line-height:1}\n.parcela{color:#d8d8e6;font-size:16px}\n.cta{display:block;text-align:center;background:linear-gradient(90deg,#d40022,#8f0016);color:#fff;font-size:23px;font-weight:900;padding:20px;border-radius:14px;text-decoration:none;margin:18px 0;text-transform:uppercase;box-shadow:0 8px 30px rgba(212,0,34,.5);animation:pulso 1.6s infinite}\n@keyframes pulso{0%,100%{transform:scale(1)}50%{transform:scale(1.025)}}\n.garantia{border:3px dashed #22c55e;background:#0a1a12;border-radius:18px;padding:26px;margin:30px 0;text-align:center}\n.garantia h2{margin-top:0;color:#22c55e}\ndetails{background:#12122a;border:1px solid #33335a;border-radius:12px;padding:16px 20px;margin:10px 0}\nsummary{font-weight:800;cursor:pointer;font-size:18px}\n.small{font-size:14px;color:#999;text-align:center}\n.sticky{position:fixed;left:0;right:0;bottom:0;background:rgba(7,7,15,.96);border-top:2px solid #b3001b;padding:10px 16px;z-index:60}\n.sticky a{display:block;max-width:760px;margin:0 auto;text-align:center;background:linear-gradient(90deg,#d40022,#8f0016);color:#fff;font-weight:900;font-size:19px;padding:16px;border-radius:12px;text-decoration:none;text-transform:uppercase}\n.pagto{text-align:center;color:#d8d8e6;font-weight:700}\n</style></head><body>\n<div class="topbar"><span>PLANTÃO</span> TECHNEWS PRO • OFERTA DO FUNIL</div>\n<div class="wrap"><div class="kicker">TECHNEWS PRO • KIT COMPLETO GUIA + PLANILHA</div><h1>Seu salário não evapora. Ele <em>vaza</em> — e dá para fechar o vazamento.</h1><p class="sub">Guia + planilha para organizar o dinheiro da casa, sair da dívida cara e montar reserva, traduzindo a notícia econômica em decisão prática. Sem promessa milagrosa: método de 15 minutos por semana.</p>\n<div class="badges"><span class="badge">⚡ Acesso imediato</span><span class="badge">🛡️ Garantia de 7 dias</span><span class="badge">📱 Funciona no celular</span><span class="badge">💰 Pagamento único</span></div>\n<div class="hero"><img src="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgMCAgMDAwMEAwMEBQgFBQQEBQoHBwYIDAoMDAsKCwsNDhIQDQ4RDgsLEBYQERMUFRUVDA8XGBYUGBIUFRT/2wBDAQMEBAUEBQkFBQkUDQsNFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBT/wAARCAQ4BDgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD7Tooor+Jz9bCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigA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FABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAV6r+z78C/wDhe2u6ppv9t/2H9hthceb9k+0b8sFxjemOvXJryqvqr/gn3/yPXij/ALBqf+jRXh53iauEy+rXoO0orR6Pqu+h5ObV6mGwVStSdpJaP5rueL/HP4S/8KX8cf8ACO/2r/bH+ix3P2n7P5H3i3y7d7dNvXNdv8CP2TdW+M2gXGuXWq/8I5pW/wAu1me089rojhyq70woPG7Jycjsa9m+K/wLufjV+1D5c4eDw5YabayahcrwWG58RIf7zYPPYAn0B1v2pvjrafCLwtD4E8ImOz1ma2WE/ZflGnW2MADHR2HC9wPm4+XPyrzrGYmjh8HgpXxE0nKVlaK7tWt+G3m0fNvNsViKVDC4V3rTScnZe6u7Vrfht5tHz3oH7Omj+KPjTefD/S/HAuls7aSSbVBpoCechAaJE875sZ5bcOQRg4zXq/8Aw7v/AOqgf+UX/wC6K+O4LiW1nSeGV4ZkYMkkbFWUjoQR0Nfpp4n1a+i/Zdu9RS8uE1D/AIRUT/a1lYS+Z9mB37853Z5znNVnuIzPL50FQxOk7R1jHfvt1vt0KzivmGBnRVGvpO0fhjv32632Pmfw/wDsTLr3jbxV4fXxsI/7C+y5uRpe7zjNGz42+cNu3bjqc57V1H/Du/8A6qB/5Rf/ALor5M0rxbrmhNcNpus6hp7XDBpja3UkRkPPLbSMnk9fU19s/sI+I9W8ReGPFUmq6pe6m8V5CqNeXDzFAUOQCxOKecyzjLcPLFRxScVyq3JG99E3s93d/gPNXmmAoyxEcTdKytyx30Te3V6nM/8ADu//AKqB/wCUX/7or5Z+InhH/hAfHGt+Hftf27+zbp7b7T5fl+ZtP3tuTj6ZNel/tHePvE+l/G/xdaWXiPVrS1iuwscEF9KiINi8BQ2BXjF7e3GpXct1dzy3VzKxeSaZy7ufUseSa93J4Zi4KvjK6nGUU0uVK17PdJHsZXDHOKrYqtzxkk0rJWvr0RDXoPwm+Bfiv4y3sseg2iJZQMFn1G7YpbxH0yASzf7KgnkZwK4SytJdQvILWBd808ixIvqxOAPzNfpnrtxp37MvwCnfTreOQaNZrHEpGBcXLsFDtjk7pG3H2z0xUZ7mtXL406OGjerUdo326a/irf8AAIzjMqmCjTpYdXqVHZf180eCQf8ABPO8a1DTeOIEucf6tNMZkz/vGUH9K8Z+Nn7OPiD4IQWl3qd/p+oWF5KYYJbWQiQsASd0bAEcDqMjkc81g6r8dfiFrGrvqU/jLWkuWbcBb3skMaeyohCqPYDFReL/AIl+LvjDdaHZa/qbarPa/wCjWhdFQ5kYDnaBknCjJ54FLCYfOaNaM8ViIyh9pctmtOlkuvcMLQzWlVjLE1oyh1VrW9NF+Jo/CT4BeLfjNcSHRLWODToW2TaleMUgRuu0EAlmx2UHGRnGa95t/wDgnndtbhp/HMMc+OUj0suuf94yg/pX0D4lvdP/AGcPgPcy6bbxtFodisUCMMCadmCKzY67pH3N9TX58at8c/iDrOrPqNx4y1pLlm3gW97JDGnsqIQqj2ArxMLjs2z2dSrgqipUouyuk2/vT/TfqeTh8ZmWcSnUwk1TpxdldXb++/8AXc7f4sfsjeM/hdpk2rIbfxBo0I3TXNgGEkK/3njIyB7qWA74rw+v0V/ZG+MWofF3wLqNn4gkW91fSJVgmnZRmeGRTsZx0LfK6n12g9Sa+L/2hfAkHw5+MHiLRbNBFYLMLi1QdEikUSBR7LuK/wDAa9TJs0xNXFVcux6XtYa3WzWn+afo9tD0MrzHEVMRUwOMS9pDW66r+mv8j3TQP2A/7c0LTtS/4TvyPtltHceV/Y+7ZvUNjPnjOM9cV81fEnwPc/Dfx1rXhq6l8+XTrgxCfZs81CAyPtycblKnGTjPU1+k8viseCvhV4R1WRgtqo0u3uC3QRzGOEsfp5gb/gNfLf7fPgn+zPG2h+J4Y8Q6pam2nYD/AJaxHgn3KOo/4BXh5DneNxOO9ji580JcyjolrGz6JdDyMmzbF18Z7LEzvGXMlolqteiXQ8E+FPw8ufip4+0nwzaz/ZGvXYPc+X5ghRVLM5XIzgKeMjJwM19DeLv2Df8AhFvCmta1/wAJz9q/s2ymvPI/sjZ5nlxs+3d55xnbjODj0q1+wF4JV7/xL4xuUAjto1063kboGbEkp9iAI+fRjX0Jq/ixfHP7PPibXYwBBe6PqckGBj91tmEeffYFzSzrPMbRzFUMJO0IuMZaJ3crvqn0/IWa5vi6WOVLDStCLinonq9eq7H5xfDnwf8A8J/450Tw59r+wf2lcrb/AGny/M8vPfbkZ+mRX1L/AMO7/wDqoH/lF/8Auivn39nP/kufgr/sJR/1r6x/bq8Q6r4d8DeHJtK1O80yWTUWV5LOd4mYeUxwSpGRXp5zjMfHM6GCwdXkU12T117p9jvzXFY2OPo4TC1ORTXZPv3XkeV+MP2B/E+j6fLc6Dr1l4gljUt9lkhNrJJ7JlmUn6kfWvmu10aeTX4dJuVezuWuRayrKhDRNv2kFTjkHt7V9v8A7DPjvxX4x0TxNBr9/eatp9lJALS7vXaRw7B/MjDtksAAhxnjPvXhP7SdpaWf7VN8tmFUPeWMsqp0EjRxFvxJOT7k08szLHLHV8txklOUI3Ukrdt+nXt95WX4/FrGVsBipKTirqSVu3+Zq/Gv9j//AIU94BuvEv8Awlv9r+RLFF9l/s3yd29gud3mt0z6V85V+jX7a3/JA9U/6+7b/wBGCvzlrs4Yx+IzDBOtipc0uZq9ktLLskdXD+Mr47COriJXlzNbJaWXax0fw58H/wDCf+OdE8Ofa/sH9pXK2/2ny/M8vPfbkZ+mRX1L/wAO7/8AqoH/AJRf/uivn39nP/kufgr/ALCUf9a+xv2yrTxhd+DtBXwdDrk14L8mcaGkzSBPLb73lc4zjrxmvPzzH42lmNDCYWsqamtW0muvdeRw5vjMXTx1LDYeryKS3aT790eR+Mv2EP8AhEvCGua5/wAJx9r/ALMsZ73yP7J2eZ5cbPt3eecZ24zg4z0NZXwo/Ys/4Wf8PtH8T/8ACY/2Z/aCO/2X+y/N8vbIyff85c/dz0HWvLNesfi/p+j3c2tW/ja20oRlbmS/S8SAI3ykOW+XBzjnrmuU0/x54m0izjtLHxFq1laRAiOC3vpY0TJycKGAHJJr0KeHzWrh3GGNi53+JRja1trWtvZnbChmVSi1DFpyvuox2ttt6M+q/wDh3f8A9VA/8ov/AN0Vn+If2Bf7B0DU9T/4Tvz/ALFay3Plf2Rt37ELbc+ecZxjODXv3wa1O8v/ANm3Rr65u57i9fSJXa5lkZpCw34JYnOeOtfnXN8R/FtzDJFL4o1qWKRSjo+oTFWB4IILcivn8rr51mNatT+tJeylZ+5HXV+XkeLl1XNsdVqw+sJezdn7sddX5eQ3wL4A174k6/Fo3h7T5NQvnG4hcBI07u7HhVGep9h1Ir6V0T/gnxrFxaq+reMLKwuCMmK0snuFB9NzPH/KvX/2MfAVp4R+DlprDRKuo64zXdxMRyI1ZliXPoFG76ua+S/i5+0t4x8feLb+4sNf1DSNESZlsrKwuHgURA4UvtILMRySc8njA4rvlmOZZrjquFy6apwpaOTV23t1v1Tt5K9+h2PHY7McXUw+BkoQp6OTV23/AEn9253Xjb9g7xdoFhLdaDq1n4k8sFjbeWbadx/sgllJ9iw/Gvmq8s59Pu5rW6hktrmFzHLDKpV0YHBUg8gg9q+uv2Nv2gPEWteNP+EM8Sapcaxb3kDyWU95IZJopUXcV3nkqUDHknBUY6msf9vXwDa6J4v0TxRZwrEdYikhuwgwGli24c+5VgP+AVvgMzxuHzH+y8xak5K8ZJWv8vk/muptg8fi6GO/s/HNSbV4yWl/6s/mup8sUUUV9wfXBRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABX1V/wAE+/8AkevFH/YNT/0aK+Va+qv+Cff/ACPXij/sGp/6NFfNcR/8imv6L80eDnv/ACLa3p+qPprxT8efC/gz4o6P4IvvNi1PVQrNdbAsMRbIiDseSWK7Rjpxkivnn9uL4Jm2ul+IekwEwzFINWjQfcfhY5voeEPvt9TXC/tyMV+OW5SQRpluQR25evpP9m/4p2Px8+Fd1ofiEJe6raQfYdTgm63MTKQsv/AhkE9mBPGRXwNHCzyTD4bOMNdxaSqLyf8AVvJpHxdLDyymjh80w92mlzryf9ffY/Oiv0t8Vf8AJpV3/wBigv8A6SivlK2/ZPvZ/j3d+AbnUm0/ThA+oWuotD5hntQwAwMgbudp7Aqeoxn7n1PwBaal8NJvBbXMyWUml/2X9oGDIE8vy93TGcDPSu7ifM8LWnhHTlezU/8At12/y2OziDH4erPDOEr2al8nb+rH5MV9u/8ABPj/AJFTxf8A9fsP/otq+WfjN8M3+EXxB1Dwy1+NTFssci3Ii8vcroGGVycEZx1NfU3/AAT4/wCRU8X/APX7D/6Lavf4mrQxGSyrU3eMuVr0bR7Wf1YVsplVpu6fK16No+cf2nP+S9eM/wDr8H/ota8wr0/9pz/kvXjP/r8H/ota8wr6XLf9yof4I/kj3sB/ulH/AAx/JGv4Ov4tK8XaHezkCC2voJpCegVZFJ/QV+hv7Y2lz6p8Adda3UubaS3uHVecoJVDH8Ac/QV+bdfef7PP7THhjx34Jt/CXjW8tbLV4rb7FIdRYLb6hDt2jLN8u4rwynqeRnJA+U4lw9eNXDZhRg5eyd2lva6f6anzmf0KsalDHUo83s3ql2un+h8GVreENQi0nxbol9OQIba+gmcnsqyKT+gr7h1H9hr4b6ldPf2ms6tY2Eh3+Tb3cTxKPRXZGOPqT9a8A/ak+Hfw++G//CMad4JvIr28P2o6k4vhcyjHleVvAO1OsmAAM8+gr0sJxBgsyqrC0VK8r9NtG9X+HXU78NnWEx9RYekpXlfptp1/rc+s/wBrzSp9Y/Z/8SC1UytB5FyVXnKJMhY/QLlvwr81K+6/2c/2ovDnijwda+EfG95b2Gp29v8AYxPqBAtr6HbtAZm4DbeCG+91GckC9ffsQ/DPW75tSsNX1S00+Rt/2ezvInhUeisyMQPqTXyuUZhHhyNTA5hFr3rppXT0S/T/ADsfOZZjVkSqYPGxa1umldPp+n+Zyv8AwT00m4jsfG2pspFrNJa20bdmdBKzD8BIn/fVeQ/tn6jDf/H3WEiYMbW3toHI/veUGP8A6EB+FfU3iT4u/DX9mbwIND0Ca1vLy3Vvs+k2U4mlklPV5nBO3J5JbnHAHAFfnz4j1+98Va/qGs6lL51/fzvcTP0BZjk4HYc8DsK9LJKdXHZpXzaUHGElaN9G9lf7l978jvymFTGZjWzKUXGDVo367a/cvxPv39oLj9jy5I4I07SyD6fv7esT4tqPjn+yBY+I0Hn6jZWsWpMw/wCesOY7n8MeafwFbf7Qf/JnV1/2DdL/APR9vXH/ALB3iqHXvA/iXwdfBLhLSb7QkMoyHgmXa6Y7gMpz/wBdK+Vw0ZUstePgveo12/k1FNfPQ+coRlTwDxsN6VVv5NRTX5F++P8AwoH9jBIf+PfWdUtBH6N9ouuW/wCBJGT/AN+66zwOMfsZ/wDcq3f/AKJkrxj9vzxz9s8ReH/CVvJ+6sYTfXKqePMk+VAfdVVj9JK9n8Ef8mZ/9yrd/wDomSrxNKX9n0MXV+OtV53872/zXqXXpy+pUcTU+KrV5n+Nv8/mfFn7Of8AyXPwV/2Eo/61+g3xp8WeAPCWjafcfEGys72wluClst5pwvFWXaTkKVbacZ5r8+f2c/8Akufgr/sJR/1r6i/4KB/8iB4Y/wCwm3/opq93PsNHF53haEm0pR3Ts+uzPYzmhHE5th6Mm0mumj6j/E37bfgLwjoLWXgnRpr2dFIt4VtRaWcZ9SOGx3wF59R1r46h8Q3/AIt+I9vrOqTm41C+1KOeaQjGWaQHgdh2A7ACuZrU8K/8jRo//X5D/wChivrMFk+EyuFR0E+aS1bd2z6TCZXhsuhN0U7vdt3Z+g37a3/JA9U/6+7b/wBGCvzlr9YPiv8ADOx+Lfg248OajdXFnazSRymW127wUbcMbgR29K8M/wCHf/g7/oYtc/OH/wCIr4LhvPsDluCdHESalzN7N6WX+R8ZkOcYTAYV0q7afM3tfoj5Y/Zz/wCS5+Cv+wlH/WvvD9or44T/AAM8PaXqcGkR6u17dG2Mck5iCAIWzkKc9K+NPh74Xt/BX7WWl6BayyT22m6+bWOWbG9lViATgAZ4r7g+NPwT0r436Lp+m6rfXlhFZ3BuEez2bmJUrg7geOa14iq4SeZ4Wrilek43e+zvbbU1z2phpY/D1MQr03G73217anyP8Tf20r34k+BNX8NS+FbewTUIxGbhL1nKYdWzt2DP3fWvmyvtHx3+w74U8K+CPEOt2+vazNcabp1xeRxymLYzRxM4BwmcEr2r4ur7LIquW1KM1litFPXfe3mfU5PUwE6Ull6tFPXfe3mfpb8D/wDk17RP+wNN/wC1K/NKv0t+B/8Aya9on/YGm/8AalfmlXicL/71jv8AH+sjyeHv94xn+P8AWR+nf7OtzF4g/Z58KrbuAG01rUsP4XQtG36qa/Mu+sp9MvrizuY2hubeRopY26q6nBB+hBr6R/ZK/aUsfhks/hbxPI0Wg3M3nW16FLC0lOAwYDnY2AcjocnGCSPdvGf7NXww+OWrSeJdO1dobq7PmT3GhXcTxTt3dlIYBj3Ixk8nJzXBhsR/q3mGJWLg/Z1XdSSut2/1s/TszioVv7CxtdYmL9nUd1JK/V/5ny5+xxpNxqX7QHh+WFSY7KO5uZmH8KeQ6A/99Oo/Gvav+ChOowpovg2w3A3ElxcTgdwqqi/zb9K9J8MaB8J/2UtGvp/7XhgvJ1HnT3tws17OByERFAOM9lUdsnjI+J/j18YLn40+PZ9ZaJrXToUFtYWrnJjhBJy2ONzEkn6gc4Fb4SU87zqGYU4NUacbJtWu9dvm/uWu5thnPNs2jjacWqVNWTel9/8AP7kec0UUV+kn3gUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFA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igAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAr6v8ACH/BNn4meNPCei+IbHXPCcVlq1jBfwR3F3dCRY5Y1dQwFuQGAYZwSM9zXyhX7qfAL/khPw4/7FvTf/SWOu3C0Y1W1I/OONM9xmR0KNTBtJybTur7I/PH/h1n8Vv+hg8G/wDgbd//ACNR/wAOs/it/wBDB4N/8Dbv/wCRq/UqivS+pUj8n/4iBnf80f8AwE/K+4/4JdfFmFCyax4SuCP4Y765BP8A31biuF8W/sDfGzwnC8//AAii6zbpyX0m7inb8I9wc/gtfsVRUvBUntc3o+ImcU5XmoSXnFr8mj+fzWdE1Hw5qM2n6tYXWmX8JxLa3kLQyxn0ZWAI/EVSr9z/AIxfAjwZ8dPDz6X4r0mK6cIVt9QiAS6tSf4o5MZHPO05U9wa/H/9on4Ca1+zx8Q7jw5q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BRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFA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qij6AAVrVpxjFTimr9GeNkebYjE4yvl+KnCo4JSU4bNPuruzT7M4miiiuU+2CiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAr0f9nL4iQ/Cj44+DfFN0xSysb9RdOOSsEgMUre+Edjj2rziinFuLTRz4ihDFUZ0KnwyTT9GrM+6v8Agpz8IrweKNE+J2lwm70TULSOxvbiD51ilUkxOxH8LowUHplP9oZ+Fa+uv2cv28JPh/4QXwH8R9EPjLwWIvs0R2pJcQQdPJZJPkmjA4CsQVHGSAAOu1GH9iHxZK1+dQ1jwvJIdzWdvDfAA/QRyqPopx6V21IwrPnhJK/Rn5/luMx3D9BZdjcNOpGGkZ048ycel0ndNbf1d4P/AASy/wCS9eI/+xam/wDSq1rxH4zSrB+1f40kchUTxjdsxPYC8bNfV/w4+PP7Kn7NWo3mseBovEWs6zcWzWj3EcUzO8RZXK4naNACyIc7c8fhXw58VPF0Hj/4meLPE9tBJa22s6rdahHBKQXjWWVnCtjjIDY4pVLQpRhdNp9DbKo18bnOJx0qE6dOcIxXOuVtrfS59p/8FYbWUax8N7gofJaC/jD443BoCR+RFfBdhYXGq39tZWkL3F3cyLDDDGMs7sQFUD1JIFfe3h39sH4P/Hn4U6b4P+O2m3dvqVgqD+1IYZJEkkVdonR4syRuR95dpU57g4HPRfFH9lv4A3B8QfDrRtU8d+MLcFtNm1MTLbWsvZ280JjHUEIzccFeourGFWftFJWf3/ccOR4zG5NgI5XUwdSVWnzJNL3JXbafPeyWuv8ASO9/4KbaY2i/Bv4Zae7BmtLowFh0JW3C/wBK8y/4JY/8l28S/wDYty/+lVtVf9sv9pfwp8efg18NrfTdYW98V2uy51qyS0miW3ma3USAM6BGHmbgNpNcp+wJ8YvCHwU+LGuaz4z1f+xtNudEks4p/s00+6UzwOF2xIxHyoxyRjjr0pynF4lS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4vw9bE5PUpUIOUm4aJNvSS6I89/YU+E+jfF34/2Gn+ILdL3SdNtJdUlspRlLgxlFRGHdd0ikjuFweCa9w/am/by8c+B/ifrXgnwElj4d0rQZfsP2k2aTTSuoAbAcFEQHhQF6DOecD5T/AGevjTe/AL4p6V4us7YX0UAeC7si2z7RA4w6hux6MD6qM5FfXXj7x/8Ase/HTVn8XeJbrV9B8Q3Kq13DDa3UcszBQBvESSRFsADcpGccmtaUv3XLCXK7+h4mdYZrOo4rHYWWIocloqMedRlfW8fNdfTtpvfsC/tGfFf44fFHXbPxf4gbWfD1hpDTFRp9tAsdw00Qj+aKJWyV87AJwcHjivib9pL/AJOF+Jn/AGMuo/8ApTJX1t8K/wBtD4U/C34k6N4W8E6F/wAId8LAJ31bWbu3knvLyfym8p2C75NocADqfm6IAQfjf43eItP8X/GTxzrukXH2vStS1u9vLS42MnmRSTuyNtYBhkEHBAPqKVaSdJR5rtM1yHB1KWc18QsL7ClOnHlVkuvW3uqTtdq7aTVziqKKK4T9JCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigD/2Q==" alt="Capa Kit Bolso Protegido 2027">\n<div><h2 style="margin-top:0">Por que <em>agora</em>?</h2><p>Para quem termina o mês no vermelho sem saber para onde foi o dinheiro, paga rotativo ou cheque especial, ou quer a primeira reserva. O próximo salário chega de qualquer jeito — a diferença é se ele encontra um plano ou o mesmo vazamento. Não é aposta, sinal ou enriquecimento rápido: aqui não tem isso.</p><a class="cta" href="https://pay.kiwify.com.br/cRQK8lN">QUERO O KIT POR R$ 27</a>\n<p class="pagto">🔒 Pagamento seguro via Kiwify • Pix, cartão ou boleto<br>⚡ Acesso imediato após a confirmação</p></div></div>\n<h2>O que muda <em>na prática</em></h2><div class="grid"><div class="card"><h3>🧭 Raio-X dos gastos</h3><p>Descubra para onde o dinheiro vai de verdade, sem achismo.</p></div><div class="card"><h3>⚖️ Orçamento 50-30-20</h3><p>A divisão simples que cabe na vida real brasileira.</p></div><div class="card"><h3>🔥 Dívida na ordem certa</h3><p>Pare de pagar juro caro primeiro: a fila certa de quitação.</p></div><div class="card"><h3>📰 Aba Plantão</h3><p>Notícia econômica traduzida em ação: dólar, juro e inflação viram decisão.</p></div></div>\n<h2>O que você <em>recebe</em></h2><ul class="check"><li>Guia completo em PDF, capítulo a capítulo, com checklist em todos</li><li>Planilha funcional: lançamentos, resumo automático, dívidas por prioridade e metas</li><li>Aba Plantão: o que fazer quando a notícia econômica aperta</li><li>Plano de 90 dias, semana a semana, sem virar refém de planilha</li></ul>\n<div class="preco-card"><span class="de">De R$ 67</span><div class="preco">R$ 27</div>\n<p class="parcela">Pagamento único. Sem mensalidade, sem pegadinha.</p><a class="cta" href="https://pay.kiwify.com.br/cRQK8lN">QUERO O KIT POR R$ 27</a>\n<p class="pagto">Pix • Cartão • Boleto — acesso imediato</p></div>\n<div class="garantia"><h2>🛡️ Garantia de 7 dias</h2>\n<p>Entre, leia, use. Se não for para você, peça reembolso em até 7 dias e devolvemos <b>100% do valor, sem perguntas</b>. O risco é nosso, não seu.</p></div>\n<h2>Perguntas <em>frequentes</em></h2><details><summary>Preciso saber de planilha?</summary><p>Não. Você preenche só as células amarelas; o resto calcula sozinho. Funciona no celular e no computador.</p></details><details><summary>Como recebo?</summary><p>Acesso imediato após o pagamento, pela Kiwify, direto no seu e-mail.</p></details><details><summary>E se eu não gostar?</summary><p>7 dias de garantia com reembolso integral, sem perguntas.</p></details>\n<a class="cta" href="https://pay.kiwify.com.br/cRQK8lN">QUERO O KIT POR R$ 27</a><p class="small">TechNews PRO. Conteúdo educacional; não é recomendação de investimento nem promessa de resultado financeiro.</p></div>\n<div class="sticky"><a href="https://pay.kiwify.com.br/cRQK8lN">QUERO O KIT POR R$ 27</a></div></body></html>',
    'guia-eleitor-sem-filtro.html': '<!DOCTYPE html><html lang="pt-BR" data-theme="dark"><head><meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1"><title>Guia do Eleitor Sem Filtro — TechNews PRO</title>\n<meta name="description" content="Fiscalize ficha, bens, contrato, emenda e promessa de qualquer político usando só fonte pública e gratuita — em 15 minutos por candidato."><meta property="og:title" content="Guia do Eleitor Sem Filtro"><meta property="og:description" content="Fiscalize ficha, bens, contrato, emenda e promessa de qualquer político usando só fonte pública e gratuita — em 15 minutos por candidato.">\n{{GA4}}<style>\n*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:system-ui,-apple-system,Arial,sans-serif;background:#07070f;color:#f5f5f5}\n.topbar{background:linear-gradient(90deg,#b3001b,#5c000e);color:#fff;text-align:center;font-weight:900;letter-spacing:2px;padding:12px;font-size:14px;position:sticky;top:0;z-index:50}\n.topbar span{background:#fff;color:#b3001b;padding:2px 10px;border-radius:4px;margin-right:8px}\n.wrap{max-width:980px;margin:0 auto;padding:34px 20px 110px}\n.kicker{color:#ffd23f;font-weight:900;letter-spacing:3px;font-size:13px;text-align:center}\nh1{font-size:clamp(34px,6vw,56px);line-height:1.05;text-align:center;margin:14px 0;text-transform:uppercase}\nh1 em{color:#ff2233;font-style:normal}\n.sub{font-size:20px;line-height:1.55;color:#d8d8e6;text-align:center;max-width:760px;margin:0 auto}\n.hero{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:center;margin:36px 0}\n@media(max-width:720px){.hero{grid-template-columns:1fr}}\n.hero img{width:100%;border-radius:18px;border:3px solid #b3001b;box-shadow:0 0 60px rgba(179,0,27,.55)}\n.badges{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin:20px 0}\n.badge{background:#151528;border:1px solid #ffd23f;color:#ffd23f;font-weight:800;padding:8px 14px;border-radius:999px;font-size:14px}\nh2{font-size:clamp(26px,4vw,36px);margin:44px 0 14px;text-transform:uppercase}h2 em{color:#ffd23f;font-style:normal}\np,li{font-size:18px;line-height:1.6;color:#e8e8f2}\n.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin:20px 0}\n.card{background:linear-gradient(160deg,#181832,#101020);border:1px solid #33335a;border-top:4px solid #b3001b;border-radius:16px;padding:22px}\n.card h3{margin:0 0 8px;font-size:20px;color:#ffd23f}.card p{margin:0;font-size:16px}\n.check{list-style:none;padding:0}.check li{background:#12122a;border-left:5px solid #22c55e;border-radius:10px;padding:14px 16px;margin:10px 0}\n.check li:before{content:"✓ ";color:#22c55e;font-weight:900}\n.preco-card{background:linear-gradient(160deg,#2a0008,#151528);border:3px solid #ffd23f;border-radius:20px;padding:30px;text-align:center;margin:34px 0;box-shadow:0 0 50px rgba(255,210,63,.25)}\n.de{text-decoration:line-through;color:#999;font-size:22px}.preco{font-size:64px;font-weight:900;color:#ffd23f;line-height:1}\n.parcela{color:#d8d8e6;font-size:16px}\n.cta{display:block;text-align:center;background:linear-gradient(90deg,#d40022,#8f0016);color:#fff;font-size:23px;font-weight:900;padding:20px;border-radius:14px;text-decoration:none;margin:18px 0;text-transform:uppercase;box-shadow:0 8px 30px rgba(212,0,34,.5);animation:pulso 1.6s infinite}\n@keyframes pulso{0%,100%{transform:scale(1)}50%{transform:scale(1.025)}}\n.garantia{border:3px dashed #22c55e;background:#0a1a12;border-radius:18px;padding:26px;margin:30px 0;text-align:center}\n.garantia h2{margin-top:0;color:#22c55e}\ndetails{background:#12122a;border:1px solid #33335a;border-radius:12px;padding:16px 20px;margin:10px 0}\nsummary{font-weight:800;cursor:pointer;font-size:18px}\n.small{font-size:14px;color:#999;text-align:center}\n.sticky{position:fixed;left:0;right:0;bottom:0;background:rgba(7,7,15,.96);border-top:2px solid #b3001b;padding:10px 16px;z-index:60}\n.sticky a{display:block;max-width:760px;margin:0 auto;text-align:center;background:linear-gradient(90deg,#d40022,#8f0016);color:#fff;font-weight:900;font-size:19px;padding:16px;border-radius:12px;text-decoration:none;text-transform:uppercase}\n.pagto{text-align:center;color:#d8d8e6;font-weight:700}\n</style></head><body>\n<div class="topbar"><span>PLANTÃO</span> TECHNEWS PRO • OFERTA DO FUNIL</div>\n<div class="wrap"><div class="kicker">TECHNEWS PRO • GUIA CÍVICO APARTIDÁRIO</div><h1>Descubra quem é o político <em>antes</em> do plantão anunciar a prisão.</h1><p class="sub">Fiscalize ficha, bens, contrato, emenda e promessa de qualquer político usando só fonte pública e gratuita — em 15 minutos por candidato.</p>\n<div class="badges"><span class="badge">⚡ Acesso imediato</span><span class="badge">🛡️ Garantia de 7 dias</span><span class="badge">🏛️ Só fonte oficial</span><span class="badge">🚫 Sem partido</span></div>\n<div class="hero"><img src="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgMCAgMDAwMEAwMEBQgFBQQEBQoHBwYIDAoMDAsKCwsNDhIQDQ4RDgsLEBYQERMUFRUVDA8XGBYUGBIUFRT/2wBDAQMEBAUEBQkFBQkUDQsNFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBT/wAARCAQ4BDgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD7Tooor+Jz9bCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigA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H6DUV+fP/Dwf4if9Abwx/wCAtz/8fo/4eD/ET/oDeGP/AAFuf/j9H/EMeIf5Yf8AgSD/AFuyvvL7j9BqK/Pn/h4P8RP+gN4Y/wDAW5/+P0f8PB/iJ/0BvDH/AIC3P/x+j/iGPEP8sP8AwJB/rdlfeX3H6DUV+fP/AA8H+In/AEBvDH/gLc//AB+j/h4P8RP+gN4Y/wDAW5/+P0f8Qx4h/lh/4Eg/1uyvvL7j9BqK/Pn/AIeD/ET/AKA3hj/wFuf/AI/RR/xDHiH+WH/gSD/W7K+8vuPmKiiiv7BPw0KKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAoorr/hT8MNX+LnjSy8PaPH+8mO+e5ZcpbQgjdI3sM9O5IHU1z4jEUsJRlXryUYRV23skjWlSnWmqdNXk9EjkKK+q/2hPhn8FvgppDaXaR6hrPjKSECO1F+dsBI4lmwPl9Qg5PsOa+VK8rJ83pZ3hvrdCnKMHs5K3N5pXbt59eh2Y7Azy+r7GpJOS3s728npuFFFFe6ecFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAdR8Pfhp4j+KeurpPhrTZNQugN0jAhY4V/vO54UfXr0GTX0rof8AwTr1q5tVbV/GVjYTkZMdnZPcqP8AgTPH/Kvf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iiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKAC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A74i6X4z0K2srvVNOEyxQ6jG7wN5kTxNuCOjfdckYYc4+lcTRUyipJxezKjJwalHdH2b/wAPV/iz/wBC94M/8Arv/wCSq5n4l/8ABRj4k/FTwHrfhLVtE8K2+m6tbm2nlsrS5WZVJBypa4YA8dwa+WKK5lhKEXdQR1vG4iSs5sKKKK6ziCvq/wABf8FKfit4B8G6R4cisPDesQaZbraxXmqWtxJcyIvC72SdQSBhc7QSAM5OSflCisqlKFVWmrm1KtUou9N2Ps3/AIer/Fn/AKF7wZ/4BXf/AMlV4d+0J+0prv7SWqaXqfiTQfD+m6nYRNAt5o9vNFJNETkJJ5krghTuIwARub1ryOis4YalTlzQjZmlTFVqseWcroKKKK6TlCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKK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uftCftKa7+0lqml6n4k0Hw/pup2ETQLeaPbzRSTRE5CSeZK4IU7iMAEbm9a8joorohCMI8sVocs5yqScpO7Crmj6zqHh7UoNR0u+udN1C3bfDdWczRSxt6qykEH6VToqydj6i+H/APwUe+MvgmCO3vdS0/xZbIAoXW7XdIB/10jKMT7sWr17S/8Agrbq0UYGo/DWyupMcta6u8AP4NC/86/P+iuOWDw83dw/T8juhjsTBWU3+f5n6EXv/BXC8kjItPhfBA/ZptcaQfkLdf515r41/wCCn/xa8RQyQaNb6H4WjYYWa0tDPOP+BTMyf+OV8g0Uo4LDx1UByx+JmrOf6fkdB42+IPiX4kaw2q+KNdv9e1A8Ce/naQqP7qgnCr7DArn6KK7EklZHA25O7CiiimIKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiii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FABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFAH/2Q==" alt="Capa Guia do Eleitor Sem Filtro">\n<div><h2 style="margin-top:0">Por que <em>agora</em>?</h2><p>Apartidário de verdade: este guia não diz em quem votar. Ele te dá a ferramenta para ninguém decidir por você — de nenhum lado. A próxima eleição chega de qualquer jeito; votar no escuro é escolha, não destino.</p><a class="cta" href="https://pay.kiwify.com.br/aDZco9N">QUERO O GUIA POR R$ 14,90</a>\n<p class="pagto">🔒 Pagamento seguro via Kiwify • Pix, cartão ou boleto<br>⚡ Acesso imediato após a confirmação</p></div></div>\n<h2>O que muda <em>na prática</em></h2><div class="grid"><div class="card"><h3>🗺️ Mapa do poder</h3><p>Quem faz o quê na sua cidade, sem juridiquês.</p></div><div class="card"><h3>🔎 Ficha no TSE</h3><p>Passo a passo para ver bens, processos e histórico.</p></div><div class="card"><h3>💸 Siga o dinheiro</h3><p>Orçamento, emenda e contrato no portal da transparência.</p></div><div class="card"><h3>🚩 Sinais de alerta</h3><p>Os sinais clássicos de contrato suspeito e fake news de 1 minuto.</p></div></div>\n<h2>O que você <em>recebe</em></h2><ul class="check"><li>Mapa do poder na sua cidade: prefeito, vereador, deputado — quem manda em quê</li><li>Ficha do candidato no TSE, passo a passo com tela a tela</li><li>Como ler orçamento, emenda e contrato sem ser contador</li><li>Filtro anti-fake-news de 1 minuto e como denunciar sem se expor</li></ul>\n<div class="preco-card"><span class="de">De R$ 37</span><div class="preco">R$ 14,90</div>\n<p class="parcela">Pagamento único. Sem mensalidade, sem pegadinha.</p><a class="cta" href="https://pay.kiwify.com.br/aDZco9N">QUERO O GUIA POR R$ 14,90</a>\n<p class="pagto">Pix • Cartão • Boleto — acesso imediato</p></div>\n<div class="garantia"><h2>🛡️ Garantia de 7 dias</h2>\n<p>Entre, leia, use. Se não for para você, peça reembolso em até 7 dias e devolvemos <b>100% do valor, sem perguntas</b>. O risco é nosso, não seu.</p></div>\n<h2>Perguntas <em>frequentes</em></h2><details><summary>É de algum partido?</summary><p>Não. É método de fiscalização com fonte oficial, serve para qualquer político.</p></details><details><summary>Preciso entender de política?</summary><p>Não. Foi feito para quem nunca abriu um portal da transparência.</p></details><details><summary>Como recebo?</summary><p>PDF imediato após o pagamento, pela Kiwify.</p></details><details><summary>E se eu não gostar?</summary><p>7 dias de garantia com reembolso integral.</p></details>\n<a class="cta" href="https://pay.kiwify.com.br/aDZco9N">QUERO O GUIA POR R$ 14,90</a><p class="small">TechNews PRO. Conteúdo educacional e apartidário.</p></div>\n<div class="sticky"><a href="https://pay.kiwify.com.br/aDZco9N">QUERO O GUIA POR R$ 14,90</a></div></body></html>',
    'kit-casa-segura.html': '<!DOCTYPE html><html lang="pt-BR" data-theme="dark"><head><meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1"><title>Kit Casa Segura — TechNews PRO</title>\n<meta name="description" content="Checklist prático para proteger casa, celular e contas: golpe do Pix, senha, câmera, fechadura e rotina da família — quase tudo custo zero ou baixo."><meta property="og:title" content="Kit Casa Segura"><meta property="og:description" content="Checklist prático para proteger casa, celular e contas: golpe do Pix, senha, câmera, fechadura e rotina da família — quase tudo custo zero ou baixo.">\n{{GA4}}<style>\n*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:system-ui,-apple-system,Arial,sans-serif;background:#07070f;color:#f5f5f5}\n.topbar{background:linear-gradient(90deg,#b3001b,#5c000e);color:#fff;text-align:center;font-weight:900;letter-spacing:2px;padding:12px;font-size:14px;position:sticky;top:0;z-index:50}\n.topbar span{background:#fff;color:#b3001b;padding:2px 10px;border-radius:4px;margin-right:8px}\n.wrap{max-width:980px;margin:0 auto;padding:34px 20px 110px}\n.kicker{color:#ffd23f;font-weight:900;letter-spacing:3px;font-size:13px;text-align:center}\nh1{font-size:clamp(34px,6vw,56px);line-height:1.05;text-align:center;margin:14px 0;text-transform:uppercase}\nh1 em{color:#ff2233;font-style:normal}\n.sub{font-size:20px;line-height:1.55;color:#d8d8e6;text-align:center;max-width:760px;margin:0 auto}\n.hero{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:center;margin:36px 0}\n@media(max-width:720px){.hero{grid-template-columns:1fr}}\n.hero img{width:100%;border-radius:18px;border:3px solid #b3001b;box-shadow:0 0 60px rgba(179,0,27,.55)}\n.badges{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin:20px 0}\n.badge{background:#151528;border:1px solid #ffd23f;color:#ffd23f;font-weight:800;padding:8px 14px;border-radius:999px;font-size:14px}\nh2{font-size:clamp(26px,4vw,36px);margin:44px 0 14px;text-transform:uppercase}h2 em{color:#ffd23f;font-style:normal}\np,li{font-size:18px;line-height:1.6;color:#e8e8f2}\n.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin:20px 0}\n.card{background:linear-gradient(160deg,#181832,#101020);border:1px solid #33335a;border-top:4px solid #b3001b;border-radius:16px;padding:22px}\n.card h3{margin:0 0 8px;font-size:20px;color:#ffd23f}.card p{margin:0;font-size:16px}\n.check{list-style:none;padding:0}.check li{background:#12122a;border-left:5px solid #22c55e;border-radius:10px;padding:14px 16px;margin:10px 0}\n.check li:before{content:"✓ ";color:#22c55e;font-weight:900}\n.preco-card{background:linear-gradient(160deg,#2a0008,#151528);border:3px solid #ffd23f;border-radius:20px;padding:30px;text-align:center;margin:34px 0;box-shadow:0 0 50px rgba(255,210,63,.25)}\n.de{text-decoration:line-through;color:#999;font-size:22px}.preco{font-size:64px;font-weight:900;color:#ffd23f;line-height:1}\n.parcela{color:#d8d8e6;font-size:16px}\n.cta{display:block;text-align:center;background:linear-gradient(90deg,#d40022,#8f0016);color:#fff;font-size:23px;font-weight:900;padding:20px;border-radius:14px;text-decoration:none;margin:18px 0;text-transform:uppercase;box-shadow:0 8px 30px rgba(212,0,34,.5);animation:pulso 1.6s infinite}\n@keyframes pulso{0%,100%{transform:scale(1)}50%{transform:scale(1.025)}}\n.garantia{border:3px dashed #22c55e;background:#0a1a12;border-radius:18px;padding:26px;margin:30px 0;text-align:center}\n.garantia h2{margin-top:0;color:#22c55e}\ndetails{background:#12122a;border:1px solid #33335a;border-radius:12px;padding:16px 20px;margin:10px 0}\nsummary{font-weight:800;cursor:pointer;font-size:18px}\n.small{font-size:14px;color:#999;text-align:center}\n.sticky{position:fixed;left:0;right:0;bottom:0;background:rgba(7,7,15,.96);border-top:2px solid #b3001b;padding:10px 16px;z-index:60}\n.sticky a{display:block;max-width:760px;margin:0 auto;text-align:center;background:linear-gradient(90deg,#d40022,#8f0016);color:#fff;font-weight:900;font-size:19px;padding:16px;border-radius:12px;text-decoration:none;text-transform:uppercase}\n.pagto{text-align:center;color:#d8d8e6;font-weight:700}\n</style></head><body>\n<div class="topbar"><span>PLANTÃO</span> TECHNEWS PRO • OFERTA DO FUNIL</div>\n<div class="wrap"><div class="kicker">TECHNEWS PRO • KIT DE PROTEÇÃO</div><h1>Você protegeu o bolso. Agora feche as <em>portas</em> do golpe e do furto.</h1><p class="sub">Checklist prático para proteger casa, celular e contas: golpe do Pix, senha, câmera, fechadura e rotina da família — quase tudo custo zero ou baixo.</p>\n<div class="badges"><span class="badge">⚡ Acesso imediato</span><span class="badge">🛡️ Garantia de 7 dias</span><span class="badge">📱 Celular blindado</span><span class="badge">🏠 Custo zero ou baixo</span></div>\n<div class="hero"><img src="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgMCAgMDAwMEAwMEBQgFBQQEBQoHBwYIDAoMDAsKCwsNDhIQDQ4RDgsLEBYQERMUFRUVDA8XGBYUGBIUFRT/2wBDAQMEBAUEBQkFBQkUDQsNFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBT/wAARCAQ4BDgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD7Tooor+Jz9bCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigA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/wDLH/wIP9bsr7y+4+9aK+Cv+G9viB/0B/DX/gLcf/H6KP8AUnN/5Y/+BB/rdlfeX3HzZRRRX9DH4aFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFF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SeMyEsGMvnKxZlIYnAOWPXrXzz8KvBUnxF+ImgeHUDbL66VZivVYR80jfgisfwr7w/aB+MEXwh1L4e2Vu620FxqitdInAWyRfLcY9P3qkf7lY8SY/F0sRRwWWtKrNNvRP3UnZap6PX7jbIMFhqlCri8em6UGktWvebWujW2n3nxV8ffCGveBfiRe6P4g1y88R3EUcbw6nes5eeJlyCNzMQAdy4yeVNedV9rft7eA/tug6D4vt48yWchsLplHJifLRk+wYMPrIK+df2b/AAJbfET4xaDpV9GJtOR2u7qNhkOkaltpHozBVPsTXp5Rm8K2TRx1X7EXzWstY76LTXe3medmmVzpZq8HT+21y37S21302+R0vwr/AGRPGXxL0yDVZmt/D2kzgPDNfBjLMp6MkY5wfViueoyK9Kuf+CfF2tuWt/HEMs+OEk0wouf94Sk/pXp/7Xfxl1L4UeDtMsNAmFnq+sSOiXKqCYIYwu8qDwGJdAD2GccgEfF2j/HL4gaJqyajb+MNZe4Vt5FzeyTRv7Mjkqw9iK+ewOI4hzui8bh60aUG3yx5U7201bTe+l/wR7mMoZHlFVYStSlUmkuZ3atfsk16/qWfix8CvFfwbuol1y1SSxnbbBqNoxeCQ9duSAVbHZgDwcZxXntfpzpz2H7R3wGgkvbeNE1ywIZQMiC5UlSy/wC5KpI+lfmTcQPazyQyqUkjYoynsQcEV73Duc1czhVo4qKVWk7Sts99fvTT/wCCeNnuVUsvnTq4aV6VRXjf5f5qwyiiivsD5YKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooA/VXTvEGn+E/hFp2s6qSNPsNIguJtqbztWJTwO54GK5rS9b8L/tV/CHUYYlkhtLwvbyxS48+zmU5RiAcZHyOOcEHHrVf4k/8msan/2Laf8Aola+NP2ZvjM/wg8fxPdysPD2p7bfUE7IM/JNj1Qk/wDASw64r+fssyWWPweIxmGbVenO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cR3FzJKv0ZiR/OvtD9pL9p/w9onhC78H+CryC/v7qE2ctzYkG3s4CNrKjDgsV+UbeF65yAK+IK9bhPCYhTxOY4iDh7aV0nva7d/x09DzOJcVQccPgKEub2UbNrvZL9NfUKKKK/Qz4YKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigD7W/Y08P+M9D0YW954a06TwPrsUl22qNMhnZtuwIybyWU4I2lRjJOecH53/aT8NaB4R+MevaX4bVItOiaMmCJtyQylAXRfYMTx25HauSsPiN4s0vTE02y8Uazaacg2raQahKkQHoEDYx+Fc+7tI7MzFmY5LE5JNfLYLKa+HzKtj6lRWmrcsU0nro5Xb1S00/A+jxeZUa+ApYKEHeDvzNq601Sslo3rqJRRRX1J84FFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFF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880rdXdmLMT9STVaiisziCiiigRc0bVrrQNXsdTspDDe2U8dzBIOqSIwZT+BAr63/wCHo/xV/wChf8Hf+AV3/wDJNfHlFUpOOzOilXq0b+zla59h/wDD0f4q/wDQv+Dv/AK7/wDkmvl34h+Nbn4j+N9a8UXtlZafe6tctdz2+noyQCRuXKhmYjJyxyx5JrnqKHJy3YVcRVrK1SVwoooqTnCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiivof9jf9lyT9orxnPcaq0tr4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JY2BDKR9p6EE1kfDr/goR4++FvgnSPCuheG/CUWlaZD5MIltLpnOSWZmIuRlizEk4HJNfMFFPnlvcv65iL83O7n2H/w9H+Kv/Qv+Dv8AwCu//kmvDvj9+0b4p/aO13TNU8TQadZvp1sbaC20uKSOEAsWZyHdzuPAJzjCrx6+W0UnOTVmyKmKrVY8s5NoKKKKk5QooooA+hfgn+3F4/8AgR4Gi8J6HYaDqOmRXEk8TarbzySR7yCyApMg25yemcsea77/AIej/FX/AKF/wd/4BXf/AMk18eUVanJaJnZHGV4RUYzdke1ftA/tYeKf2kNN0i08T6NoFm2lSyS29zpdvNHKA4AdCXmcbTtU9M5Uc14rRRUttu7OepUlVlzTd2FFFFIzCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiup+HPwu8VfFvxCmieEtFuNZ1AjcywgBIl6bpHJCovuxAr6k0X/AIJd+P7mySfV/FHh7SZWA/cI0sxUnsx2KM/Qn61SjKWyOmlhq1ZXpxufGVFfVXxJ/wCCcvxK8AaBqGt2+oaFrun2MD3M/wBnumglSNFLOxEqquAAT97PFfKtJxcdyKtGpRdqkbBRRRSMQooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAoor6k/aA/Za8KfCn9mr4f8AxC0nUNZuNa8QGwF1BezRNbp59nJO/lqsSsMMgAyx4znJ5ppN3ZtClKpGUo7R3PluiiikYhRRRQAUV9SftAfsteFPhT+zV8P/AIhaTqGs3GteIDYC6gvZomt08+zknfy1WJWGGQAZY8Zzk818t02nHRm1WlKjLlnuFFFFIxCiiigAooooAKKKKACiiigAooooAKKKKACiiigAoq1PpV7a2VveTWdxDaXOfJuJImWOXHB2sRg49qq0DCiiigQUUUUAFFFFABRXRfDnwVcfEjx74f8AC1pcRWlzq97FZJPP9yMuwG4464z0HXpXe/tO/s7XX7Nfjmy8P3Gtwa/HeWK30N1FAYG2l3Qq0ZZsEFDzkgj8QHZ2uaqlNwdRLRHkFFFFIyCivqT9mL9lrwp8afgv488Xa3qGs2upaCZxbRafNEkL7LbzRvDxMT83HBHH518t03FpJm06UqcYzltLYKKKKRiFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAVLa2st9dQ21vG0s8ziOONRksxOAB9Sair0P9nWzhv/AI+/Di3uAGhfxFYBlPRh9oTj8elC1di4R5pKPc+8vH+uaf8A8E+/2adH0Xw7b20nj7Xfke9dA2+4Cgz3DA/eWPcERenzLkH5s/nJ4t8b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UAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQB//Z" alt="Capa Kit Casa Segura">\n<div><h2 style="margin-top:0">Por que <em>agora</em>?</h2><p>Honestidade primeiro: nenhum kit torna uma casa inviolável. Este fecha as portas que o golpe e o furto oportunista usam todos os dias — onde mora quase todo o prejuízo. Um Pix errado custa mais que o kit inteiro.</p><a class="cta" href="https://pay.kiwify.com.br/8QB5fCf">QUERO O KIT CASA SEGURA POR R$ 37</a>\n<p class="pagto">🔒 Pagamento seguro via Kiwify • Pix, cartão ou boleto<br>⚡ Acesso imediato após a confirmação</p></div></div>\n<h2>O que muda <em>na prática</em></h2><div class="grid"><div class="card"><h3>📱 Celular blindado</h3><p>Biometria, rastreio, IMEI e limite de Pix configurados certo.</p></div><div class="card"><h3>🎭 Anti-golpe</h3><p>A regra contra a falsa central e a palavra-código da família.</p></div><div class="card"><h3>🔐 Senhas de verdade</h3><p>Dois fatores do jeito certo, sem travar sua vida.</p></div><div class="card"><h3>🚪 Casa fechada</h3><p>Portas, janelas, luz e câmera sem gastar fortuna.</p></div></div>\n<h2>O que você <em>recebe</em></h2><ul class="check"><li>Celular blindado: biometria, rastreio, IMEI, limite de Pix</li><li>Regra anti-golpe da falsa central + palavra-código da família</li><li>Senhas e dois fatores configurados do jeito certo</li><li>Plano de emergência e checklist mensal de 20 minutos</li></ul>\n<div class="preco-card"><span class="de">De R$ 97</span><div class="preco">R$ 37</div>\n<p class="parcela">Pagamento único. Sem mensalidade, sem pegadinha.</p><a class="cta" href="https://pay.kiwify.com.br/8QB5fCf">QUERO O KIT CASA SEGURA POR R$ 37</a>\n<p class="pagto">Pix • Cartão • Boleto — acesso imediato</p></div>\n<div class="garantia"><h2>🛡️ Garantia de 7 dias</h2>\n<p>Entre, leia, use. Se não for para você, peça reembolso em até 7 dias e devolvemos <b>100% do valor, sem perguntas</b>. O risco é nosso, não seu.</p></div>\n<h2>Perguntas <em>frequentes</em></h2><details><summary>Preciso comprar equipamento caro?</summary><p>Não. A maior parte é configuração e hábito. Câmera é opcional e o guia mostra como escolher sem gastar fortuna.</p></details><details><summary>Serve para idoso da família?</summary><p>Sim, tem rotina simples e palavra-código pensada para a família toda.</p></details><details><summary>Como recebo?</summary><p>PDF imediato após o pagamento, pela Kiwify.</p></details><details><summary>E se eu não gostar?</summary><p>7 dias de garantia com reembolso integral.</p></details>\n<a class="cta" href="https://pay.kiwify.com.br/8QB5fCf">QUERO O KIT CASA SEGURA POR R$ 37</a><p class="small">TechNews PRO. Conteúdo educacional de prevenção.</p></div>\n<div class="sticky"><a href="https://pay.kiwify.com.br/8QB5fCf">QUERO O KIT CASA SEGURA POR R$ 37</a></div></body></html>',
    'obrigado.html': '<!DOCTYPE html><html lang="pt-BR" data-theme="dark"><head><meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1"><title>Obrigado! — TechNews PRO</title>\n{{GA4}}<style>\n*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font-family:system-ui,-apple-system,Arial,sans-serif;background:#07070f;color:#f5f5f5}\n.topbar{background:linear-gradient(90deg,#b3001b,#5c000e);color:#fff;text-align:center;font-weight:900;letter-spacing:2px;padding:12px;font-size:14px;position:sticky;top:0;z-index:50}\n.topbar span{background:#fff;color:#b3001b;padding:2px 10px;border-radius:4px;margin-right:8px}\n.wrap{max-width:980px;margin:0 auto;padding:34px 20px 110px}\n.kicker{color:#ffd23f;font-weight:900;letter-spacing:3px;font-size:13px;text-align:center}\nh1{font-size:clamp(34px,6vw,56px);line-height:1.05;text-align:center;margin:14px 0;text-transform:uppercase}\nh1 em{color:#ff2233;font-style:normal}\n.sub{font-size:20px;line-height:1.55;color:#d8d8e6;text-align:center;max-width:760px;margin:0 auto}\n.hero{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:center;margin:36px 0}\n@media(max-width:720px){.hero{grid-template-columns:1fr}}\n.hero img{width:100%;border-radius:18px;border:3px solid #b3001b;box-shadow:0 0 60px rgba(179,0,27,.55)}\n.badges{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin:20px 0}\n.badge{background:#151528;border:1px solid #ffd23f;color:#ffd23f;font-weight:800;padding:8px 14px;border-radius:999px;font-size:14px}\nh2{font-size:clamp(26px,4vw,36px);margin:44px 0 14px;text-transform:uppercase}h2 em{color:#ffd23f;font-style:normal}\np,li{font-size:18px;line-height:1.6;color:#e8e8f2}\n.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin:20px 0}\n.card{background:linear-gradient(160deg,#181832,#101020);border:1px solid #33335a;border-top:4px solid #b3001b;border-radius:16px;padding:22px}\n.card h3{margin:0 0 8px;font-size:20px;color:#ffd23f}.card p{margin:0;font-size:16px}\n.check{list-style:none;padding:0}.check li{background:#12122a;border-left:5px solid #22c55e;border-radius:10px;padding:14px 16px;margin:10px 0}\n.check li:before{content:"✓ ";color:#22c55e;font-weight:900}\n.preco-card{background:linear-gradient(160deg,#2a0008,#151528);border:3px solid #ffd23f;border-radius:20px;padding:30px;text-align:center;margin:34px 0;box-shadow:0 0 50px rgba(255,210,63,.25)}\n.de{text-decoration:line-through;color:#999;font-size:22px}.preco{font-size:64px;font-weight:900;color:#ffd23f;line-height:1}\n.parcela{color:#d8d8e6;font-size:16px}\n.cta{display:block;text-align:center;background:linear-gradient(90deg,#d40022,#8f0016);color:#fff;font-size:23px;font-weight:900;padding:20px;border-radius:14px;text-decoration:none;margin:18px 0;text-transform:uppercase;box-shadow:0 8px 30px rgba(212,0,34,.5);animation:pulso 1.6s infinite}\n@keyframes pulso{0%,100%{transform:scale(1)}50%{transform:scale(1.025)}}\n.garantia{border:3px dashed #22c55e;background:#0a1a12;border-radius:18px;padding:26px;margin:30px 0;text-align:center}\n.garantia h2{margin-top:0;color:#22c55e}\ndetails{background:#12122a;border:1px solid #33335a;border-radius:12px;padding:16px 20px;margin:10px 0}\nsummary{font-weight:800;cursor:pointer;font-size:18px}\n.small{font-size:14px;color:#999;text-align:center}\n.sticky{position:fixed;left:0;right:0;bottom:0;background:rgba(7,7,15,.96);border-top:2px solid #b3001b;padding:10px 16px;z-index:60}\n.sticky a{display:block;max-width:760px;margin:0 auto;text-align:center;background:linear-gradient(90deg,#d40022,#8f0016);color:#fff;font-weight:900;font-size:19px;padding:16px;border-radius:12px;text-decoration:none;text-transform:uppercase}\n.pagto{text-align:center;color:#d8d8e6;font-weight:700}\n</style></head><body>\n<div class="topbar"><span>✓</span> COMPRA CONFIRMADA</div>\n<div class="wrap"><div class="kicker">TECHNEWS PRO</div>\n<h1>Obrigado! Seu acesso já foi <em>enviado</em> para o seu e-mail.</h1>\n<p class="sub">Confira a caixa de entrada (e o spam) — o link da Kiwify chega em minutos. Comece pelo Capítulo 1 e pela aba Lançamentos da planilha: 7 dias de anotação mudam o jogo.</p>\n<div class="hero"><img src="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgMCAgMDAwMEAwMEBQgFBQQEBQoHBwYIDAoMDAsKCwsNDhIQDQ4RDgsLEBYQERMUFRUVDA8XGBYUGBIUFRT/2wBDAQMEBAUEBQkFBQkUDQsNFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBT/wAARCAQ4BDgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD7Tooor+Jz9bCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigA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/wDLH/wIP9bsr7y+4+9aK+Cv+G9viB/0B/DX/gLcf/H6KP8AUnN/5Y/+BB/rdlfeX3HzZRRRX9DH4aFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFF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SeMyEsGMvnKxZlIYnAOWPXrXzz8KvBUnxF+ImgeHUDbL66VZivVYR80jfgisfwr7w/aB+MEXwh1L4e2Vu620FxqitdInAWyRfLcY9P3qkf7lY8SY/F0sRRwWWtKrNNvRP3UnZap6PX7jbIMFhqlCri8em6UGktWvebWujW2n3nxV8ffCGveBfiRe6P4g1y88R3EUcbw6nes5eeJlyCNzMQAdy4yeVNedV9rft7eA/tug6D4vt48yWchsLplHJifLRk+wYMPrIK+df2b/AAJbfET4xaDpV9GJtOR2u7qNhkOkaltpHozBVPsTXp5Rm8K2TRx1X7EXzWstY76LTXe3medmmVzpZq8HT+21y37S21302+R0vwr/AGRPGXxL0yDVZmt/D2kzgPDNfBjLMp6MkY5wfViueoyK9Kuf+CfF2tuWt/HEMs+OEk0wouf94Sk/pXp/7Xfxl1L4UeDtMsNAmFnq+sSOiXKqCYIYwu8qDwGJdAD2GccgEfF2j/HL4gaJqyajb+MNZe4Vt5FzeyTRv7Mjkqw9iK+ewOI4hzui8bh60aUG3yx5U7201bTe+l/wR7mMoZHlFVYStSlUmkuZ3atfsk16/qWfix8CvFfwbuol1y1SSxnbbBqNoxeCQ9duSAVbHZgDwcZxXntfpzpz2H7R3wGgkvbeNE1ywIZQMiC5UlSy/wC5KpI+lfmTcQPazyQyqUkjYoynsQcEV73Duc1czhVo4qKVWk7Sts99fvTT/wCCeNnuVUsvnTq4aV6VRXjf5f5qwyiiivsD5YKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooA/VXTvEGn+E/hFp2s6qSNPsNIguJtqbztWJTwO54GK5rS9b8L/tV/CHUYYlkhtLwvbyxS48+zmU5RiAcZHyOOcEHHrVf4k/8msan/2Laf8Aola+NP2ZvjM/wg8fxPdysPD2p7bfUE7IM/JNj1Qk/wDASw64r+fssyWWPweIxmGbVenO8beWtvXt5pI/bcfm0cFiaGFxCTo1IWl89L+nf1Z55408Iaj4C8U6loGrReTfWMpicDow6q6+qsCCD6EV9CfsCf8AJSvEP/YIP/o6OvU/2yPgunjrwmnjTRYlm1bSod04h5+02nUkY6lMlh/sluvFS/se/A6PwRoVv41k1Rru713Tk22qRbY4I2KvgnJLN8o54HXg9a+tzDiDD5hw7OdR2qS91r+8rN+ia1V/Tc+ZwOR18FnkYQV4R95P+7t999Px2PEv26/+S0Wv/YHg/wDRkteF+E/+Rq0b/r9h/wDQxX2Z+2d8D4/EGl3nxDi1RoLjS7OOCWxeLckqCQgFWBypzJ3BzjtXxn4T/wCRq0b/AK/Yf/QxX0PDeKo4nJoRpO7hHlfk0v8Agnh59hquHzabqKyk7rzVz79/bU/5IPqP/X5bf+jK/O2v0S/bU/5IPqP/AF+W3/oyvztrzeBf+RVL/G/yid/GP/IyX+Ffmwr6n/YB/wCR58Uf9g5P/Ror5Yr6n/YB/wCR58Uf9g5P/Ror2+Kf+RNiPRfmjyOHf+RrQ9X+TOZ/bh/5Lcf+wZb/AM3qj+xfotzqfx40u7hRjDp1tc3E7DoqtE0Qz/wKRa+qvi5+y54a+LXi3/hItZ1fUrGUQJbmO1eJU2rnByyHnmqFj4h+D/7LPh27t9P1C3kvpPmlht5hdX90y/dDY4UcnGdqjJ7k18LTz+lVyWOWYOEp1pQ5LJaK6s9fQ+yqZLUpZtLMMVOMKSlzXb1dndHmv/BQXU4T/wAIVpwYG4X7VcMvdVPlKv5kN/3zXtn7PN4dP/Z18MXQXeYNNeUKTjO1nOP0r4E+L/xR1D4v+OLvxBfoIEYCG1tVbcLeFc7UB7nkknuWPTpX39+zraLqH7PPha1diqT6e8TFeoBZxx+dYZ9gJZZkGEw1bdTu/mpNr5XsbZLjI5hneKxFLZx0+XKk/na54J/w8F1D/oSrb/wYt/8AG6+ZfHvit/HPjPWfEElstm+pXT3JgV94j3HOM4Gfyr7L/wCGBPB//Qw65+cP/wARXyj8cvh/Z/C34oax4Z0+5nu7SyEJSa52+Y2+FJDnaAOrkdK+s4er5DPEzhlUGp8t38Wya7t9Wj5rPKOdRoRnmUk4X0+Hez7LsmcJX6E/sQf8kPj/AOwjcf8AstfntX6E/sQf8kPj/wCwjcf+y1HHP/IqX+NfkyuD/wDkZP8Awv8ANFW7/aD+B3gnX7+e2021t9cgnkSeax0MJO0gYh/3mxcknPOea+ef2jf2n5/jLBDouk2Uul+HIJRMyzsPOuXGdpcAkKBk4UE88k9MeS/EH/kffEv/AGE7n/0a1YFd+WcNYHCzhjPenNJWcne2nTb5djizDiDGYmE8L7sYNu6irX9dz7Y/4J+/8ix4v/6/IP8A0Bq9e0/48eD7r4wXfgL7Nc2fiGJmjF1PDGsMzhA2xXDliSp4yozgjrjPkP8AwT9/5Fjxf/1+Qf8AoDV8/wD7RuoXOk/tE+KL6zme2u7a/jmhmjOGR1RCrA+oIBr4qrlNLOeIMbQqNpqN0+ztFK/da7H1tLM6mVZJhK1NXTlZryvJu3Zntf7dniDxnYPp2leYkPgm+UMDbKQ0s68mOZs844ZQMA9eSvHmf7FOow2Px1sopSA13ZXEEee7bd/8kNfUnhXVdE/ay+BUltqISO8kTyLtUGWtLxBlZUHYHhh6hipPWvhK6tfEHwS+JYSRfsmu6FeK6kglGKnKkeqMuD7q1evknLi8sxGRyioVoKSa730UvPWyb9O6PLzfmw2Y0M4jJzpSaa8rbx8utvn2PpX/AIKC6TcE+DNTVS1qv2q2duyufLZR+IDf98mvjyv0U0P4p/DT9prwP/Yutz21rdThTNpV7OIZ4ZR0eFjjdg5wy9jggZIrn7D9ij4aaBfJqWoatqV5YRtv+z3t3EkLD0dlRSR9CK58m4gpZJg1l+Y05RqU72Vt7tvT7/Trc6M1ySrm+KeOwM4yhO2t9rJLX7vXyO3/AGVNOl0L9n7wst5+5LxTXXz8ARvNI6n6FWB/Gvzj1+9TUte1K7i4juLmSVfozEj+dfaH7SX7T/h7RPCF34P8FXkF/f3UJs5bmxINvZwEbWVGHBYr8o28L1zkAV8QV63CeExCnicxxEHD20rpPe127/jp6HmcS4qg44fAUJc3so2bXeyX6a+p+k/wR/5Ni0T/ALA03/s9fmxX6T/BH/k2LRP+wNN/7PX5sVhwl/veYf8AXz9ZG3E3+64H/B+kT7Y/4J+/8ix4v/6/IP8A0BqtfFP9tC8+HPxB1rw3H4Vgvk0+YRC4a9ZC+VDZ27Djr61V/wCCfv8AyLHi/wD6/IP/AEBq7H4gfsb+GfiH4x1TxHe61q1tdahIJZIoDFsUhQvGUJ7etfLY2eVw4hxTzWN4WVt97R7NdLn0eEhmM8jwyy2Vp3d9try7+dj5C+O/xsn+OGv6dqk+kx6Q1na/ZhHHOZQ3zls5KjHWvuX4ByJ4h/Zz8NxWrgGTSmtAw7Ou6M/+PA18iftPfADR/gcnhs6TqN9f/wBpm5En20p8nl+VjbtUdfMOc+grqP2SP2j9O+HkE3hLxRObbRp5jNZ3xBK20jY3I+OiMRnPY5zwcj6HOMHSzPIqNTKItwpu6Wt7JtPR676nh5ViqmX5xVp5pJKU1ZvS13ZrbTbQ+Zbm3ls7iWCeNoponKOjDBVgcEH8ajr9CvGX7Lnw2+MuqzeJdO1Ka3mvG8yefRLqKSCdz1cgqwDHuVIyckgkk15L8cPgH8LvhP8ACzWpbDVWvvFf7gWaX2ooZ8meMSbIk2g/Jv6qcCvawfFuCxc6dBRl7STSa5dm9NX2Xft0PJxXDGLw0Z1nKPs4pu990tdF3f59ST9gjwH9r1nXvF9xHmO0jGn2rEceY+GkI9woQfSQ16Z8e/2XNU+NnjWPWv8AhKINNtYLVLWC0azaQoASzEneOSzHt0x6V1Xwo0WD4F/s8W097GI5rLTpNVvlbhjKymQofcfKn/ARXwTcfGz4g3E8kp8ceIkLsWKx6rOqjJzgAPgD2FfK4Wnj87zfE5hgKqgoPkTavp5b9r/M+kxE8FlGWYfA42m5ufvNJ218/vt8j9FfEXw2n8TfBW48F6pdpqF8+lrafbNm0SToo8uUgk4+dVY8+tfGX7GVwNG+PtvZXamG4mtLq1Eb8ESKu4j64javX/2H/itq/ix/Euga/rF7q95EI762lv7l55An3JAGckhQfLOOmWPrXkP7SOj33wX/AGij4h0fFv8AapU1qzbHy7yx81T6gur5Ho49anK8NWoVsdkFeS5qkXKL2V2un3r7mGY4ilWpYPO6MXywkk1u7J/8B/eejf8ABQXSbgnwZqaqWtV+1Wzt2Vz5bKPxAb/vk18eV+imh/FP4aftNeB/7F1ue2tbqcKZtKvZxDPDKOjwscbsHOGXscEDJFc/YfsUfDTQL5NS1DVtSvLCNt/2e9u4khYejsqKSPoRXXk3EFLJMGsvzGnKNSneytvdt6ff6dbnPmuSVc3xTx2BnGUJ21vtZJa/d6+R2/7KmnS6F+z94WW8/cl4prr5+AI3mkdT9CrA/jX5x6/epqWvaldxcR3FzJKv0ZiR/OvtD9pL9p/w9onhC78H+CryC/v7qE2ctzYkG3s4CNrKjDgsV+UbeF65yAK+IK9bhPCYhTxOY4iDh7aV0nva7d/x09DzOJcVQccPgKEub2UbNrvZL9NfUKKKK/Qz4YKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigD7W/Y08P+M9D0YW954a06TwPrsUl22qNMhnZtuwIybyWU4I2lRjJOecH53/aT8NaB4R+MevaX4bVItOiaMmCJtyQylAXRfYMTx25HauSsPiN4s0vTE02y8Uazaacg2raQahKkQHoEDYx+Fc+7tI7MzFmY5LE5JNfLYLKa+HzKtj6lRWmrcsU0nro5Xb1S00/A+jxeZUa+ApYKEHeDvzNq601Sslo3rqJRRRX1J84FFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFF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880rdXdmLMT9STVaiisziCiiigRc0bVrrQNXsdTspDDe2U8dzBIOqSIwZT+BAr63/wCHo/xV/wChf8Hf+AV3/wDJNfHlFUpOOzOilXq0b+zla59h/wDD0f4q/wDQv+Dv/AK7/wDkmvl34h+Nbn4j+N9a8UXtlZafe6tctdz2+noyQCRuXKhmYjJyxyx5JrnqKHJy3YVcRVrK1SVwoooqTnCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiivof9jf9lyT9orxnPcaq0tr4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JY2BDKR9p6EE1kfDr/goR4++FvgnSPCuheG/CUWlaZD5MIltLpnOSWZmIuRlizEk4HJNfMFFPnlvcv65iL83O7n2H/w9H+Kv/Qv+Dv8AwCu//kmvDvj9+0b4p/aO13TNU8TQadZvp1sbaC20uKSOEAsWZyHdzuPAJzjCrx6+W0UnOTVmyKmKrVY8s5NoKKKKk5QooooA+hfgn+3F4/8AgR4Gi8J6HYaDqOmRXEk8TarbzySR7yCyApMg25yemcsea77/AIej/FX/AKF/wd/4BXf/AMk18eUVanJaJnZHGV4RUYzdke1ftA/tYeKf2kNN0i08T6NoFm2lSyS29zpdvNHKA4AdCXmcbTtU9M5Uc14rRRUttu7OepUlVlzTd2FFFFIzCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiup+HPwu8VfFvxCmieEtFuNZ1AjcywgBIl6bpHJCovuxAr6k0X/AIJd+P7mySfV/FHh7SZWA/cI0sxUnsx2KM/Qn61SjKWyOmlhq1ZXpxufGVFfVXxJ/wCCcvxK8AaBqGt2+oaFrun2MD3M/wBnumglSNFLOxEqquAAT97PFfKtJxcdyKtGpRdqkbBRRRSMQooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAoor6k/aA/Za8KfCn9mr4f8AxC0nUNZuNa8QGwF1BezRNbp59nJO/lqsSsMMgAyx4znJ5ppN3ZtClKpGUo7R3PluiiikYhRRRQAUV9SftAfsteFPhT+zV8P/AIhaTqGs3GteIDYC6gvZomt08+zknfy1WJWGGQAZY8Zzk818t02nHRm1WlKjLlnuFFFFIxCiiigAooooAKKKKACiiigAooooAKKKKACiiigAoq1PpV7a2VveTWdxDaXOfJuJImWOXHB2sRg49qq0DCiiigQUUUUAFFFFABRXRfDnwVcfEjx74f8AC1pcRWlzq97FZJPP9yMuwG4464z0HXpXe/tO/s7XX7Nfjmy8P3Gtwa/HeWK30N1FAYG2l3Qq0ZZsEFDzkgj8QHZ2uaqlNwdRLRHkFFFFIyCivqT9mL9lrwp8afgv488Xa3qGs2upaCZxbRafNEkL7LbzRvDxMT83HBHH518t03FpJm06UqcYzltLYKKKKRiFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAVLa2st9dQ21vG0s8ziOONRksxOAB9Sair0P9nWzhv/AI+/Di3uAGhfxFYBlPRh9oTj8elC1di4R5pKPc+8vH+uaf8A8E+/2adH0Xw7b20nj7Xfke9dA2+4Cgz3DA/eWPcERenzLkH5s/nJ4t8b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UAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQB//Z" alt="Capa Kit Casa Segura">\n<div><div class="kicker" style="text-align:left">ANTES DE SAIR — OFERTA ÚNICA NESTA PÁGINA</div>\n<h2 style="margin-top:8px">Você protegeu o bolso. <em>E a casa?</em></h2>\n<p>Quem organiza o dinheiro vira alvo de outro prejuízo: golpe do Pix, celular roubado com banco aberto, furto oportunista. O <b>Kit Casa Segura</b> fecha essas portas — celular blindado, limite de Pix, senhas, câmera e rotina da família.</p>\n<span class="de">De R$ 97</span><div class="preco">R$ 37</div>\n<a class="cta" href="https://pay.kiwify.com.br/8QB5fCf">SIM, ADICIONAR POR R$ 37</a>\n<p class="pagto">🛡️ Mesma garantia de 7 dias • Pagamento único • Acesso imediato</p>\n<p class="small"><a href="https://infoprodutos93-sys.github.io/technews-pro/" style="color:#aaa">Não, obrigado. Vou só com o que já comprei.</a></p>\n</div></div><p class="small">TechNews PRO.</p></div></body></html>',
}

def gerar_paginas_vendas():
    # Evento explicito de clique no checkout (18/dez/2026): sem isso o GA4
    # so registra a visita a pagina; o clique no botao dependia da medicao
    # otimizada estar ligada. Nao altera o link do checkout.
    produtos = {
        'kit-bolso-protegido.html': 'kit-bolso-protegido-2027',
        'guia-eleitor-sem-filtro.html': 'guia-eleitor-sem-filtro',
        'kit-casa-segura.html': 'kit-casa-segura',
        'obrigado.html': 'kit-casa-segura-upsell',
    }
    urls=[]
    for rota, pagina in PAGINAS_VENDAS.items():
        rastreio_checkout = (
            "<script>document.addEventListener('click',function(e){"
            "var a=e.target.closest('a[href*=\"pay.kiwify.com.br\"]');"
            "if(!a||!window.gtag)return;"
            f"gtag('event','click_checkout',{{produto:'{produtos.get(rota, rota)}',"
            "pagina:location.pathname,link_url:a.href,transport_type:'beacon'});});</script>"
        )
        html = pagina.replace('{{GA4}}', ga4_html())
        if 'click_checkout' not in html and '</body>' in html:
            html = html.replace('</body>', rastreio_checkout + '</body>', 1)
        with open(rota, 'w', encoding='utf-8') as f:
            f.write(html)
        urls.append(rota)
    return urls

# --- Paginas gratis do funil (20/dez/2026): PDF de 1 pagina com valor real
# + botao direto pro checkout. DM entrega ESTA pagina (nao so a de vendas):
# a pessoa recebe o gratis, ve a oferta na mesma tela e clica. PDFs embutidos
# em base64 pra o robo regenerar sem apagar. Nao alterar links Kiwify.
PAGINAS_GRATIS = [
    {
        'rota': 'gratis-planilha.html', 'pdf': 'planilha-mapa-15-minutos.pdf',
        'selo': 'GRÁTIS • PLANILHA', 'produto': 'kit-bolso-protegido-2027',
        'titulo': 'Para onde seu dinheiro está vazando?',
        'sub': 'Baixe o mapa de 15 minutos: a regra 50-30-20 com o salário de R$ 1.743, os 3 vazamentos invisíveis e a ordem certa de pagar dívida.',
        'bullets': ['50-30-20 calculado no salário mínimo real', 'Rotativo: R$ 1.000 viram R$ 2.011 em 5 meses', 'Checklist de hoje: avalanche, assinatura, reserva'],
        'oferta': 'Kit Bolso Protegido 2027 — guia + planilha completa com 6 abas que calcula sozinha.',
        'preco': 'De R$ 67 por R$ 27', 'checkout': 'https://pay.kiwify.com.br/cRQK8lN',
        'urgencia': 'Janeiro chega com IPVA e material escolar: quem organiza agora não entra no rotativo.',
    },
    {
        'rota': 'gratis-eleitor.html', 'pdf': 'eleitor-fiscalize-10-minutos.pdf',
        'selo': 'GRÁTIS • ELEITOR', 'produto': 'guia-eleitor-sem-filtro',
        'titulo': 'Fiscalize qualquer político em 10 minutos',
        'sub': 'Baixe o roteiro de 1 página: só fonte oficial — TSE, Portal da Transparência, Câmara e Diário Oficial. Sem partido, sem filtro.',
        'bullets': ['Quem financiou a campanha e quanto custou', 'Como ele votou, não o que ele postou', 'Sinais de alerta: obra fantasma, parente nomeado'],
        'oferta': 'Guia do Eleitor Sem Filtro — passo a passo completo, apartidário, pra usar em toda eleição.',
        'preco': 'De R$ 37 por R$ 14,90', 'checkout': 'https://pay.kiwify.com.br/aDZco9N',
        'urgencia': '2026 é ano de eleição: quem aprende a fiscalizar agora não vota no escuro depois.',
    },
    {
        'rota': 'gratis-seguranca.html', 'pdf': 'seguranca-blindagem-20-minutos.pdf',
        'selo': 'GRÁTIS • SEGURANÇA', 'produto': 'kit-casa-segura',
        'titulo': 'Blindagem anti-golpe em 20 minutos',
        'sub': 'Baixe o checklist de 1 página: WhatsApp, Pix e celular fechados contra o golpe que explora pressa e descuido.',
        'bullets': ['Verificação em duas etapas do WhatsApp em 5 min', 'Limite do Pix noturno e a ligação falsa do banco', 'IMEI e Celular Seguro antes do roubo acontecer'],
        'oferta': 'Kit Casa Segura — checklist completo do Pix, do celular e da casa, incluindo pais e avós.',
        'preco': 'De R$ 97 por R$ 37', 'checkout': 'https://pay.kiwify.com.br/8QB5fCf',
        'urgencia': 'Golpe não avisa a data: a blindagem vale antes do primeiro prejuízo, não depois.',
    },
]

PDFS_GRATIS_B64 = {
    'planilha-mapa-15-minutos.pdf': 'JVBERi0xLjQKJZOMi54gUmVwb3J0TGFiIEdlbmVyYXRlZCBQREYgZG9jdW1lbnQgKG9wZW5zb3VyY2UpCjEgMCBvYmoKPDwKL0YxIDIgMCBSIC9GMiAzIDAgUiAvRjMgNCAwIFIKPj4KZW5kb2JqCjIgMCBvYmoKPDwKL0Jhc2VGb250IC9IZWx2ZXRpY2EgL0VuY29kaW5nIC9XaW5BbnNpRW5jb2RpbmcgL05hbWUgL0YxIC9TdWJ0eXBlIC9UeXBlMSAvVHlwZSAvRm9udAo+PgplbmRvYmoKMyAwIG9iago8PAovQmFzZUZvbnQgL0hlbHZldGljYS1Cb2xkIC9FbmNvZGluZyAvV2luQW5zaUVuY29kaW5nIC9OYW1lIC9GMiAvU3VidHlwZSAvVHlwZTEgL1R5cGUgL0ZvbnQKPj4KZW5kb2JqCjQgMCBvYmoKPDwKL0Jhc2VGb250IC9IZWx2ZXRpY2EtT2JsaXF1ZSAvRW5jb2RpbmcgL1dpbkFuc2lFbmNvZGluZyAvTmFtZSAvRjMgL1N1YnR5cGUgL1R5cGUxIC9UeXBlIC9Gb250Cj4+CmVuZG9iago1IDAgb2JqCjw8Ci9BIDw8Ci9TIC9VUkkgL1R5cGUgL0FjdGlvbiAvVVJJIChodHRwczovL3BheS5raXdpZnkuY29tLmJyL2NSUUs4bE4pCj4+IC9Cb3JkZXIgWyAwIDAgMCBdIC9SZWN0IFsgMzkuNjg1MDQgMzkuNjg1MDQgNTU1LjU5MDYgMzI4LjI1MiBdIC9TdWJ0eXBlIC9MaW5rIC9UeXBlIC9Bbm5vdAo+PgplbmRvYmoKNiAwIG9iago8PAovQW5ub3RzIFsgNSAwIFIgXSAvQ29udGVudHMgMTAgMCBSIC9NZWRpYUJveCBbIDAgMCA1OTUuMjc1NiA4NDEuODg5OCBdIC9QYXJlbnQgOSAwIFIgL1Jlc291cmNlcyA8PAovRm9udCAxIDAgUiAvUHJvY1NldCBbIC9QREYgL1RleHQgL0ltYWdlQiAvSW1hZ2VDIC9JbWFnZUkgXQo+PiAvUm90YXRlIDAgCiAgL1RyYW5zIDw8Cgo+PiAvVHlwZSAvUGFnZQo+PgplbmRvYmoKNyAwIG9iago8PAovUGFnZU1vZGUgL1VzZU5vbmUgL1BhZ2VzIDkgMCBSIC9UeXBlIC9DYXRhbG9nCj4+CmVuZG9iago4IDAgb2JqCjw8Ci9BdXRob3IgKGFub255bW91cykgL0NyZWF0aW9uRGF0ZSAoRDoyMDI2MTIyMDE1MTgxMSswMCcwMCcpIC9DcmVhdG9yIChhbm9ueW1vdXMpIC9LZXl3b3JkcyAoKSAvTW9kRGF0ZSAoRDoyMDI2MTIyMDE1MTgxMSswMCcwMCcpIC9Qcm9kdWNlciAoUmVwb3J0TGFiIFBERiBMaWJyYXJ5IC0gXChvcGVuc291cmNlXCkpIAogIC9TdWJqZWN0ICh1bnNwZWNpZmllZCkgL1RpdGxlIChQYXJhIG9uZGUgc2V1IGRpbmhlaXJvIGVzdFwzNDEgdmF6YW5kbz8gXDIwNCBUZWNoTmV3cyBQUk8pIC9UcmFwcGVkIC9GYWxzZQo+PgplbmRvYmoKOSAwIG9iago8PAovQ291bnQgMSAvS2lkcyBbIDYgMCBSIF0gL1R5cGUgL1BhZ2VzCj4+CmVuZG9iagoxMCAwIG9iago8PAovRmlsdGVyIFsgL0FTQ0lJODVEZWNvZGUgL0ZsYXRlRGVjb2RlIF0gL0xlbmd0aCAyNzcwCj4+CnN0cmVhbQpHYiIvZz8kImFZKDVEO04vJ2MrVy0+PTBZcHU3J0FGdWpDKDMsJyZIWz9eKyZZNF9vSWQ1RihOVzAzQihsWC5DWzVTQWAkYSVFZVI+XEBNPGE1bSZAI3M6MElWWzM9NHFuNjVKckBrLzw/Pyt0VmsxQE5kO2AmdHNWdDE0UUZIaVZUOTo/M0FDUV4waFdQNGQ6Z3A5Jmo5SSlacjwsbjUkXEAnV0hxVik9b2ElMGZlNVxjRSU0SUJZNmRvKjc6SCkyQ205QSlPajw2M25fJmVpMXNTIV0iWkBeLEk8Iys7X1VlV0hTajdrQktwZ3EnQHEoTjNzTG83YC5hcXJdZzlOVFQtbDpIPEBLUHByLWJdbEBNXGJRTnVEX1g/LTNwKiNaLj4pQEpnYDdaSTdvRCtrKz40PGRcKXREMi1mLyleK2RlcmFYZkI5Jl1dOnQ1LDBTYkZbJCEzUTA6UjIzQVIvPmY2MVVXb2taY104aEdJL2hYW3M6aFBxZGdncCY9VVJYLUNvcSlCYnNaZVxoaihtWmA6X01UI0ZHIThJL251Lzs+aGJTbEQrUihzLWlySGk7Qmo7TjpuJ1RWVyVrVCU3TGgjVXNnaGxYSTI5WCtsKVxqZzsxWmVsTGcvPW0pOV9VNG4rQ2JBJUpyQG5ONSc+dVwxOzg/RmhpXSE+J2BzJEU1JTklciRbJ2NzOCUnM11MI0onLUJ0WkdJXz8sbiNXazEwWj1ibUtQX1RNWSJjR0skP11bTjRZZGNuSWNKLidXaWBkLHFNW0tHZE5fTFhjWlBOIj8qQT5kb2NmSComMCUuNFVWSi44NVs0QWdMO2JIPSZhcF9QZlkyNmpMclU9P3AnUidIaywjPSotOmVdRWhYZ1hCal9nRCkxMltUNShodDhnTyxsMEJePiFLSUpcbTRbOT89Qy1WJlxAWipPaS9COyozM0NsQD5JX0ZjT24odHNLTCRvKTBKOlYrcGg9PkdYMmdvPC1eQGJASk1BKl89bTplTVIsIjphNSQ7RWZrNGk/P2ZMQDxnLUNbI0txUWg/L2M3KigjWD8+WE9MITc+KD8+bDMiX0dQczw7RCNKR24vJWpoXD5gMGltZyhwOV1vM2trLidGLjFNPGwuUDBXRlMmSSMwMUBeb1g0KTpiazNbcilMTVlmMClGJm9BVVteU3FNOihHRVNgZTIvQm84MFlqVUVmNVhmTDBXJDhdKVIqNidFLidVcl09ZVNXJEZJUjQ1RWRyNiVNNlt1TC84Lyh0XiQtJEBNTUReOSgwJWBcKDckLGpQa09mTl8uPnRnTnJtLWY7MT4ldDs9LjpPbSwpN1JNYTxPUSgjKmMwZU10MVRmOkkqWD8zY0ZUY2NIbHImPWNoSW1rWSNtTWBYbWNEV05wJFohPERIWy5PUlRROyhwV0lEb1lyQzBhMFMoPFtRT05TZUMiISQoSGZXWXBcQVozb0IhV2VacGtkUjwhTVhiS0Q+Tzk3c2hWamgrb2c8Vj8kPDwoS3Q4QmFEZXInXyQpckgscUYuJnRWUXFCTW1UZCRMaWteZyI/RWhDOiMhQigibkM1RCoqU1JWXiE3ci0sPzpiR3MkRHIydXM5QVVMaExoUig+SzExOjZgSW9ZLSo0JXM3WHQzMCohRS9yZWs6R2trR0RoXDgkX1gwMERbLy9gTE4hXSJMMDdXVDApOzhYakdHaEY8YyNFX0o6I05DJVoibGFpTzRYK2g1NGc9UT1LXm9WYExAWTF1IzRLOmlMS2FYWj5oJVxyQ0pYP1knQiVtSS8hQk9FcEBtN1BlKzVUNnI7LEI6Y0pQLmFJOTklY2hwRnIhYCNqXS4jLVY5dUNrTCJxUVJIZSEzQHV1UzpJcFZlOHFDXUpUVjpYMyxFWV4sVnVtQj45J1lrIVdTJWxkLXBUPCpQXWlgUVg0RllzKkJMPUYxOSxJLjNVLUgxOyQ/SC9yPSwwdC1QSHNGJ2hISU9BZUY9TmY3WG5NXDguKi85c2JwQkg+JSZbR21XY2dyX0dIQW5mLFsnaS85Vz4qZSE9M2I7LVtMRCFQaSxcJU5yakghV1NaSVFhcV03WzUyaUoxUFVIUixyMCs0VjM9aCUrdGxPWmtHMEVRQk0yQS1cLkthPUcyWGAjVkNiYEpVc2RpQlIqNU4vVDo3LW5zNDk1JSksNlRPP2tTJEkmOklnbGcqZWBxaGJvbHFDNjpiJEA/TGokQEI0P25IU3RgYlxuVWtLR0xZa1tbQFpJVi1qdCE4altQSTZxUykuKUZsPWc4cmAwRydfXi9iJ19aP2c3LSEtTkAtTWFiZSUhX0g6WkouQ18+QEAtSlIzZ0FdOSEvOlQnXEB1QCtWRnNIRklFU1lNXUEtM2kyR3NYOC5fMj9pRzBEbVouRUI3PFlWT0pjN3Q4VXBpZEY4X1I1L0ZiNmIkNCQsZzNxO2c2RTJwKEZpbVRGIjhRYS9acC8iLCloP2c4a0EoaiVJPVhjJ1VDJEJvUEUyRlVWaUpeQCpFVj9gT0lEZylEJmNMTWBGQUBMK1VSajgpTEQ2IUdHQTNeT2ZFP0ckSTM2T3MyQ2tMPCRiUkwiQjdXWz1oPzVOUEVbbVc4XUhsZFQib05MMUtoOWQjI0JOWFdPZ29xZzk/S0dCaWs2MTxrcW1eV0BnbEF1Oi1OXGdCMGNlRVMqUzg4VjwtZlhPTS5OSk9BOVpoSF09bjRIPCI+Wl83LS5lYTsqIiZQNDlZT2VVNCxAbCEwaVhabVlxRkBQUUNxayJoZ0hAaCxcdDVoXHVWZiVPVE5DXyhcWCRoWCwiPzZcZk8haSVBaC1IS09wPSVyVicrIUtVTD4rK0ptWkE9VVhWRGpQKU0wVWkiPklyNTNVRDZGRzEjRjImX3I3SFNNMy8mUis1IVwvWz8mam8qZ1tRIT5EKVpPPWJycEJSYFxfKVFWVCNDMm1QMSFOcENDJTImTm9AKV5dXVJOVVhDTSNjNDcsbEJuR1Q4RmthSDZNTyZeaWIsMW5rXG5eaSshbjErOihiNihtMm5RcUUqLj11dSFAbV1sQFAmcXUwQE5UYl1dKF8uLE5QSE5eWCouVWwyIT4/K2EyNTVoPklyOExkXEh1TTdeNEY7VGBtLjIwT2tjWzlLP3BDbi9EXkY4IiswRUBCMi9aI21vUFE/QipIMDNsKFVNOkMpPG5tN2MqXExZcW82O1tIJSpjWSRRaXFdaFxWPSUpX1x0RVw6P0ArRlYmU0dtbVtDYF9aOjhmbTk6JkFebTRhRkdqUTVDWmRxIixncigvSj5nKzRlQ0kxdSFAMS1aSFpOPHVJY09KSk4tLy81PWAjbigmZnMqYyRRcCdRKkMnT1B1aCpjJ091cHFjbkU0TjBFPE1mM3IvX0RtPT85IyFbQ21ORyYxdGs+MXROMGVoViQpOFc9OVNHQztxQ2wyZlMqTShPQ1xPSyJpYmQiK1NeJHVOYkRxYVZaLSRIXDNwNiw1VlA5X2pzXTdLYFY8bk9YZ0YjOUI6Y1h0WS5UIiJNaTJcUCJRSSU0VmFSNVY1VjtoPlYpV2w0ZVxwSjdfSGVLKktuTD9rOy5xP0AmdF5AKS9ZLG9Eb3VEVWtyZiUyU2k4JEgvOTFUVlpFVF03W19AQUxFSzVJOTA3USxAZjlKOlsiWkZkLHNHPyZVKXAzYjktaFNyImchIyFsYn4+ZW5kc3RyZWFtCmVuZG9iagp4cmVmCjAgMTEKMDAwMDAwMDAwMCA2NTUzNSBmIAowMDAwMDAwMDYxIDAwMDAwIG4gCjAwMDAwMDAxMTIgMDAwMDAgbiAKMDAwMDAwMDIxOSAwMDAwMCBuIAowMDAwMDAwMzMxIDAwMDAwIG4gCjAwMDAwMDA0NDYgMDAwMDAgbiAKMDAwMDAwMDYzMCAwMDAwMCBuIAowMDAwMDAwODUyIDAwMDAwIG4gCjAwMDAwMDA5MjAgMDAwMDAgbiAKMDAwMDAwMTIzMCAwMDAwMCBuIAowMDAwMDAxMjg5IDAwMDAwIG4gCnRyYWlsZXIKPDwKL0lEIApbPGU0ZTE2MWU0MmU5ZmU1NWVkOWZiNDdhZDhkMGRiYzU3PjxlNGUxNjFlNDJlOWZlNTVlZDlmYjQ3YWQ4ZDBkYmM1Nz5dCiUgUmVwb3J0TGFiIGdlbmVyYXRlZCBQREYgZG9jdW1lbnQgLS0gZGlnZXN0IChvcGVuc291cmNlKQoKL0luZm8gOCAwIFIKL1Jvb3QgNyAwIFIKL1NpemUgMTEKPj4Kc3RhcnR4cmVmCjQxNTEKJSVFT0YK',
    'eleitor-fiscalize-10-minutos.pdf': 'JVBERi0xLjQKJZOMi54gUmVwb3J0TGFiIEdlbmVyYXRlZCBQREYgZG9jdW1lbnQgKG9wZW5zb3VyY2UpCjEgMCBvYmoKPDwKL0YxIDIgMCBSIC9GMiAzIDAgUiAvRjMgNCAwIFIKPj4KZW5kb2JqCjIgMCBvYmoKPDwKL0Jhc2VGb250IC9IZWx2ZXRpY2EgL0VuY29kaW5nIC9XaW5BbnNpRW5jb2RpbmcgL05hbWUgL0YxIC9TdWJ0eXBlIC9UeXBlMSAvVHlwZSAvRm9udAo+PgplbmRvYmoKMyAwIG9iago8PAovQmFzZUZvbnQgL0hlbHZldGljYS1Cb2xkIC9FbmNvZGluZyAvV2luQW5zaUVuY29kaW5nIC9OYW1lIC9GMiAvU3VidHlwZSAvVHlwZTEgL1R5cGUgL0ZvbnQKPj4KZW5kb2JqCjQgMCBvYmoKPDwKL0Jhc2VGb250IC9IZWx2ZXRpY2EtT2JsaXF1ZSAvRW5jb2RpbmcgL1dpbkFuc2lFbmNvZGluZyAvTmFtZSAvRjMgL1N1YnR5cGUgL1R5cGUxIC9UeXBlIC9Gb250Cj4+CmVuZG9iago1IDAgb2JqCjw8Ci9BIDw8Ci9TIC9VUkkgL1R5cGUgL0FjdGlvbiAvVVJJIChodHRwczovL3BheS5raXdpZnkuY29tLmJyL2FEWmNvOU4pCj4+IC9Cb3JkZXIgWyAwIDAgMCBdIC9SZWN0IFsgMzkuNjg1MDQgMzkuNjg1MDQgNTU1LjU5MDYgMzI2LjU1MTIgXSAvU3VidHlwZSAvTGluayAvVHlwZSAvQW5ub3QKPj4KZW5kb2JqCjYgMCBvYmoKPDwKL0Fubm90cyBbIDUgMCBSIF0gL0NvbnRlbnRzIDEwIDAgUiAvTWVkaWFCb3ggWyAwIDAgNTk1LjI3NTYgODQxLjg4OTggXSAvUGFyZW50IDkgMCBSIC9SZXNvdXJjZXMgPDwKL0ZvbnQgMSAwIFIgL1Byb2NTZXQgWyAvUERGIC9UZXh0IC9JbWFnZUIgL0ltYWdlQyAvSW1hZ2VJIF0KPj4gL1JvdGF0ZSAwIAogIC9UcmFucyA8PAoKPj4gL1R5cGUgL1BhZ2UKPj4KZW5kb2JqCjcgMCBvYmoKPDwKL1BhZ2VNb2RlIC9Vc2VOb25lIC9QYWdlcyA5IDAgUiAvVHlwZSAvQ2F0YWxvZwo+PgplbmRvYmoKOCAwIG9iago8PAovQXV0aG9yIChhbm9ueW1vdXMpIC9DcmVhdGlvbkRhdGUgKEQ6MjAyNjEyMjAxNTE4MTErMDAnMDAnKSAvQ3JlYXRvciAoYW5vbnltb3VzKSAvS2V5d29yZHMgKCkgL01vZERhdGUgKEQ6MjAyNjEyMjAxNTE4MTErMDAnMDAnKSAvUHJvZHVjZXIgKFJlcG9ydExhYiBQREYgTGlicmFyeSAtIFwob3BlbnNvdXJjZVwpKSAKICAvU3ViamVjdCAodW5zcGVjaWZpZWQpIC9UaXRsZSAoRmlzY2FsaXplIHF1YWxxdWVyIHBvbFwzNTV0aWNvIGVtIDEwIG1pbnV0b3MgXDIwNCBUZWNoTmV3cyBQUk8pIC9UcmFwcGVkIC9GYWxzZQo+PgplbmRvYmoKOSAwIG9iago8PAovQ291bnQgMSAvS2lkcyBbIDYgMCBSIF0gL1R5cGUgL1BhZ2VzCj4+CmVuZG9iagoxMCAwIG9iago8PAovRmlsdGVyIFsgL0FTQ0lJODVEZWNvZGUgL0ZsYXRlRGVjb2RlIF0gL0xlbmd0aCAyNzcxCj4+CnN0cmVhbQpHYiIvZ2JBdT5zKDVEUjBNUi9bPVZvT0U6I18zXzA7QkE/UlwxMj9uLSJVW0NTY3I7UEQwQWpSX0ZvM1RUNzI2PixSP2khUHVSS3VTPm8tVjdAYkJCNHMjNVFLUl9lVV5ZS00jSTckNShFVC9daSpmKkg5QyVJQE5SZyJeTFBcNVo5LztrZlxkbkMqRGMvWU89XkslZ1JFTjBZbyxcTDg3OSxnNS9oXyxpJzdPI2tgS1NvQXIrL1g+I1BZY0UiXWk1RTRLYyM8IzpybHIwIWZNbzUyUiMxM0pPL0kvJU8sT1dWQlNTTE8nITwzXDkoNnVdbWs2R1phZ2EzXDokZjg/WUsnMHBhXiE6XS8wXEw3citWcy1NIU5PMklROD9cRnFOaDRKc0FgRlJhTVhxZzxJdVZFOkJIWyFdP3FoVj44SXBkQ1Y1alpkWEtzJyFuSzw+YFU5UkRnZDcmXGpcTi5gQypdbGg3PmxcJTQsPjJ0WEIsamk/NDdbJy5ZN1RpPiowbGJkUCIvXUVTbjhNNk1aWlFnTz1ZLE0zIkRNJyVqJE4tYFI8LWIoLjMlOTsnRiEhN3BpKFQrZmJbLS9nTUhQc2MzY0FmRGdadF5lbWN1WkRuX3AvaV07QGNpcC5jbGIqcFRhXTwnTSlPNkMzWEtCa1EuKjloakgzVThhOVVUalIpXjZLVy1fV0doR0k8TFZXSmUqXXQlOzZxcy0uKD48UGo2anErWDVsQmNYJy4pY2BqaVdcPFFeXydBNCFuXk9zdTxwLGFsJlxUYk0tUlEzTmRVTVEmX0QkPyJURDxNPlNeKihlViZpTydyUVIjSCJZUVt0RzBgXTZaT1hYQGkiRVw9IlkwbUk3a2E2TCdRK1UrJzRUX044S2dUclkoWVspTHU3cDpaJFIqVEkjQjcqc2JtR19pIlU7N1gkQWRbWUdfWz07ZTlvYXVEUUJFT2RLR2xPcGdFajwkTiouWGkzKWgvXUVBUTpKOU5oSyxOYDBfL2VvNkM7UScvV0UvKjE3SC5tMWNoPF1GUiFNRi90b25SdCdeYFldMiM0TjtcRGohZ2JGcU9JNFVddURPT00rXD1mVDxnUmw1aTxqLml1RW4qZ2YlcE9dKkA+P1lMJD1OZ1dmOzhGXD9yOT8vPUBSUT83SXJJPGc4Mm1ZbCQnL1YwczxKRmg7LU9pPENPcTVlNSkpJ29BdDJYO1smLjZkRmRVVj43LnJPSGNXZ10hSkBbUksjOVZRSl9CRm5NUVA2KjlFZWdAZkFicFshMHFjIUZrcSclR0RDXk1aKTxkXzJNUFVUNTAvIT5Bc2ZkLSJxX1ZSa0NIKS9WWy03S1tsKEZDLCJmXUlAcTFHdDBfbG9hW3VOYnQ1QkFNU0EhTmYuTEpYaFdbTjBZVnFjXCNMSGtcLUNDSyYyMCxBJShtKHBAVWhCYXJyR0d1cyJQbFJsZmRXUS8jPjhWYmpTRUhzXXInTmJSLS0pSCU1ZTtgUSJjQTlWNididEQ2QCshNFAhN3EiV2UiZl9iJ08xMUssY0YnY21UJzFWRlBYZHFiUCY7THE4Pl91aDp0NlBUXTg9cCZxNmI+OmZ1THJFJV1Qc2loLl8qYFBgIWFcV2JhNW5TanJBXjVUS1lfZlhhJC5BNU8qcihFQEB1ZShOUDo3NzYiTjNXSyQmRC5jMksnTDhRNzErMSgwP108ZD5JZDtGLzNLLFhQTl1qSD9LOWJjST5XMXVpbmJYZidaUj5FPylNbEFoLzRBYjcocUdEYyFiXi9IcVJuTiNYKT41X1RvPCxgVWM2Rmw2OV85JVRtVj1dNUlITWNaNUtELlRZITVYdWUrJG4sLys2aCZDcVhWTz1yVDE8UC5pRzxPMC9yaTVZUSZeRy1sdCtsT1dIM11EcFp0KGwhTW8pL2ZkTjpOKj1HI0Q8bVs9Pkk7P3NoN2MnQU5zSERwT0ZzVStIOGdeRSpocCxyMzhyNmM7J1EpNEAjRClsZ0Mwc15xdGNOciN0VG5YJS5qIy5MZz5zXyJcYFgxSiZac1w7SV5jMSpQPlZIXy0vMVAvNC41NjYoYDdOMzxzYXRrKygzTk9mZyxlIiIoO1QmJUBPNFwjLSdvL208IUAtMi82OT5yY1w4RlpGRlRSVWJAQ0RhcEIybCovXEUmRXBNJUpSN3BuSzU2ckMpQ2lqKlk1aixPYUMyJ2o6czg2XC5ARD4tZEBpbTshPHAuTEAqaVxcSzNqcmJEUig5MkBnIyl1cUZKZSspdE9xYXFpJFNPb2g/aEMuZFQvMDw3byoncCw8IkgrPyM4RS5vPVVHQmUzaE82NCRCPjBabTRNTElsMWFtOFUmJmEkR0RCTUxsMV4/bGRqRFo1dEUoJGpTWDJAaCE1PzFSYkRrPVdjMltjYmNAWVImJlI2ZmFcXDJpVk5FNSFyTGIzOT1mQVc+XHUrbS4vPi0tLF0vSEIjUUxcJGQmZmBoWSdOMTRKSmB1JlJHWmlZSmclQ0siRnFVcVZMJU5PcVVEL2Bebj01cVpnSU0pKGRzWy5bY0sqck1SRypPNDA/JmEuJ1UySlMka0xwKVdYSmVXUmROUFM5UEBnMjM1YUg/VyhELWBwUms7THRbOC4hNE4mKGdYRiIhTTkkPlZdbmEjTSosQFhZRC1bTFtXcExYWSZbRTdONFpjXVUmW1NuKkNQPTRAbV1pczVXSC8vXEhUOilfKDJdQFJfbmNnKUc1LltBRFMjWDFfRyszKVxHPWhHM0FoNExycHNZVWkxJlpYWVdgKkZZVjNrNFMmSTJANyU+cllMaEZHSS0vYjlFNFEhZSxHTDBsSTxpLS8+Oy5NRiJOWm9dJzgnPURoSD1gZmkoXFoxSVFTPVA0I283LkdHLztROV5cdHBlSiQ/cllqK0JZXkJUa1EmJG9LdEQsWnBBVEMlYzZwJDEpZmhlb25vTVlAdUY2QnRGL2JbQjAwV1JeSzRdVDtgZ2NVQEkiaEIkIy1fcVZrcjo7KFFeYVInYGooJz8lVzNGcVJyUFJDZyRSSFVOJj06O3FzSmBgL15YPTVzV05TPUU9Jk1dSj5dVlojLWBYX3NebiM8XT45NUZLTkFFPUUscCdBU0ZDNSopRyg8NWxPXmsxT3U9Qj9OJU1kLV45aSlaTyVYZ0IzWlw0VHBmMm9XMitGWmNdVV9BYz48Jm5aNlk0JWQvI20nTktvWyhWPWMqNXMoWU0oPi1sVVZGMkdkVDcoYzE2UXExKWFsKUw1bWE0XFdDbVwpR2xtPnVgNVcuJFxLWjtYInBscy1aXXBwLzlZTWNNWFhaYmQuajNga1JqNWZhUENrJmpqUVl1SkJdNVRIWWVeXUYvNUk1VSw9LHVGbiNYU0ZuZTlwKTdcSVhoY2InMWlFNmBbdVsmYSdMWUc/Z2EkZDBqYFtPJVtdKHA1aWAuUiNJZllIT1RbOjRtY05TaUFNXGRiOmc8RFtVSEVzcFAiJGEzcTk9aUZPZiVLMSJfRUNNdFM5XDA5JXMuU25ZZkBuImxzXmNEIkRMW3NLKidyai8waG0nQ2dzWGpVPSskSyM6MDE3bDZqck5NIW07Tj03L3AnL0NvUWEkTVIpZicobihHNU5hUixiQiw9aDREZypxaVgoZz9yVzIhKz5PdWc9RlQ/ZGomSWVVQV5RIUU1SjNYPm9FRjhgVyNwX3BEN0V+PmVuZHN0cmVhbQplbmRvYmoKeHJlZgowIDExCjAwMDAwMDAwMDAgNjU1MzUgZiAKMDAwMDAwMDA2MSAwMDAwMCBuIAowMDAwMDAwMTEyIDAwMDAwIG4gCjAwMDAwMDAyMTkgMDAwMDAgbiAKMDAwMDAwMDMzMSAwMDAwMCBuIAowMDAwMDAwNDQ2IDAwMDAwIG4gCjAwMDAwMDA2MzEgMDAwMDAgbiAKMDAwMDAwMDg1MyAwMDAwMCBuIAowMDAwMDAwOTIxIDAwMDAwIG4gCjAwMDAwMDEyMzYgMDAwMDAgbiAKMDAwMDAwMTI5NSAwMDAwMCBuIAp0cmFpbGVyCjw8Ci9JRCAKWzwwYTAwODliZmQ2YjBlOWRhNTg2OTJjMjY2MmJkOGY2ND48MGEwMDg5YmZkNmIwZTlkYTU4NjkyYzI2NjJiZDhmNjQ+XQolIFJlcG9ydExhYiBnZW5lcmF0ZWQgUERGIGRvY3VtZW50IC0tIGRpZ2VzdCAob3BlbnNvdXJjZSkKCi9JbmZvIDggMCBSCi9Sb290IDcgMCBSCi9TaXplIDExCj4+CnN0YXJ0eHJlZgo0MTU4CiUlRU9GCg==',
    'seguranca-blindagem-20-minutos.pdf': 'JVBERi0xLjQKJZOMi54gUmVwb3J0TGFiIEdlbmVyYXRlZCBQREYgZG9jdW1lbnQgKG9wZW5zb3VyY2UpCjEgMCBvYmoKPDwKL0YxIDIgMCBSIC9GMiAzIDAgUiAvRjMgNCAwIFIKPj4KZW5kb2JqCjIgMCBvYmoKPDwKL0Jhc2VGb250IC9IZWx2ZXRpY2EgL0VuY29kaW5nIC9XaW5BbnNpRW5jb2RpbmcgL05hbWUgL0YxIC9TdWJ0eXBlIC9UeXBlMSAvVHlwZSAvRm9udAo+PgplbmRvYmoKMyAwIG9iago8PAovQmFzZUZvbnQgL0hlbHZldGljYS1Cb2xkIC9FbmNvZGluZyAvV2luQW5zaUVuY29kaW5nIC9OYW1lIC9GMiAvU3VidHlwZSAvVHlwZTEgL1R5cGUgL0ZvbnQKPj4KZW5kb2JqCjQgMCBvYmoKPDwKL0Jhc2VGb250IC9IZWx2ZXRpY2EtT2JsaXF1ZSAvRW5jb2RpbmcgL1dpbkFuc2lFbmNvZGluZyAvTmFtZSAvRjMgL1N1YnR5cGUgL1R5cGUxIC9UeXBlIC9Gb250Cj4+CmVuZG9iago1IDAgb2JqCjw8Ci9BIDw8Ci9TIC9VUkkgL1R5cGUgL0FjdGlvbiAvVVJJIChodHRwczovL3BheS5raXdpZnkuY29tLmJyLzhRQjVmQ2YpCj4+IC9Cb3JkZXIgWyAwIDAgMCBdIC9SZWN0IFsgMzkuNjg1MDQgMzkuNjg1MDQgNTU1LjU5MDYgMzQyLjk5MjEgXSAvU3VidHlwZSAvTGluayAvVHlwZSAvQW5ub3QKPj4KZW5kb2JqCjYgMCBvYmoKPDwKL0Fubm90cyBbIDUgMCBSIF0gL0NvbnRlbnRzIDEwIDAgUiAvTWVkaWFCb3ggWyAwIDAgNTk1LjI3NTYgODQxLjg4OTggXSAvUGFyZW50IDkgMCBSIC9SZXNvdXJjZXMgPDwKL0ZvbnQgMSAwIFIgL1Byb2NTZXQgWyAvUERGIC9UZXh0IC9JbWFnZUIgL0ltYWdlQyAvSW1hZ2VJIF0KPj4gL1JvdGF0ZSAwIAogIC9UcmFucyA8PAoKPj4gL1R5cGUgL1BhZ2UKPj4KZW5kb2JqCjcgMCBvYmoKPDwKL1BhZ2VNb2RlIC9Vc2VOb25lIC9QYWdlcyA5IDAgUiAvVHlwZSAvQ2F0YWxvZwo+PgplbmRvYmoKOCAwIG9iago8PAovQXV0aG9yIChhbm9ueW1vdXMpIC9DcmVhdGlvbkRhdGUgKEQ6MjAyNjEyMjAxNTE4MTErMDAnMDAnKSAvQ3JlYXRvciAoYW5vbnltb3VzKSAvS2V5d29yZHMgKCkgL01vZERhdGUgKEQ6MjAyNjEyMjAxNTE4MTErMDAnMDAnKSAvUHJvZHVjZXIgKFJlcG9ydExhYiBQREYgTGlicmFyeSAtIFwob3BlbnNvdXJjZVwpKSAKICAvU3ViamVjdCAodW5zcGVjaWZpZWQpIC9UaXRsZSAoQmxpbmRhZ2VtIGFudGktZ29scGUgZW0gMjAgbWludXRvcyBcMjA0IFRlY2hOZXdzIFBSTykgL1RyYXBwZWQgL0ZhbHNlCj4+CmVuZG9iago5IDAgb2JqCjw8Ci9Db3VudCAxIC9LaWRzIFsgNiAwIFIgXSAvVHlwZSAvUGFnZXMKPj4KZW5kb2JqCjEwIDAgb2JqCjw8Ci9GaWx0ZXIgWyAvQVNDSUk4NURlY29kZSAvRmxhdGVEZWNvZGUgXSAvTGVuZ3RoIDI2ODAKPj4Kc3RyZWFtCkdiIi9nPkJBUS8oISM1KS5GLTAyQD9eQVlgL1BTSkE3V2EmSENBdWhbXiwta2gkOT1BLSlSSzoscTFkOjpaIkJdIT9vWGsyZjBXJTlKI0lyMzB1alwqdFEuOV5kJF1TOi5xPUYib1wqJy1TQihQN3BJYztNZyc5T1InQW1dOFBKbzhBImlCMGBDYjBOPTBrVVs8W1g+bTg7QG0wY0pmXE1lZiE7V1MyIjdRMTtOc2k3PDEoOThqXURPPG11O2kpODhhKE4oNUFJaDsnQShMZHM/WCZcLGJlazxmXDZAOj81Pjc1NTxUJ1pATWhVYFY4SWJxQmhrMTZDczNkLEddaj80Tl9rRG5JVCExLDQlNmArIyw/Km5sOlpjVFxdRCtYLzciKT1FOSlITmpGc0VJTFZANEdyQSFtLVRTL3EjdFReUzliaSNjOyZsIjM7W3FwUVdKVlcmJ0dWbEd1P2ItKmI4YTlLb0xMWWpJO3VLQUwzYT1TLF4uJE1KXWUva2kkY1s9VnJLaylpb09vVEpHRWtnOGFaSWlYWWxTS0lWNls2Qy50cTw4cXBlaE9OZ3JeQStbRCIyUFVAZmZ0R25vKz9DVVMkbmAnXCEwYVkndF8/NGEmTEcuXSp1R2tyY3VzMmIhJ2ElV10ickQyNWI7XjIlPUIvYmFOWD8wLlRNMVo/MlkiQmg2W1xXYHJgMFglc1cpLmdRY1czXGZKYz4ncWdGVVtFdFZBaCVFKlMjLzYsPTsjOkFqXDJfMiJgWUFTW1VRKmtCMktYbzJRXGpjOEg7RSNtMWUzWktNMlE6amx0IkJfRChDcEtrSDtoaXVIYzRtcFFwOUtNLEZlKjFTPUdFY25nIlZCZipGQjVxclJoaWhXcStJdE5eYkkkYlU2VHAnPz03TXRibCJpTTBBb1ouXT9sSlNgXjtCQVVNclZPZzkhTTJjaFphM2teJ0xjYl9LWz5bQjFdPm88JDg3bFVGaEZoJTMvTVhQNzpHcWwla2pSVmosQkA9KlZzPj0jYVRFKDtBJkJHanQtKEwpZm5EKmNncDJGcXAiblZsQzoiKUg/XFNQPCs0V2pLdUF0NiZAOS0jbiM0TTtjL1d1LyEvWiRUVD9rMyhZQTklOT1qcHJlJCVwTip1PT1LRGRJZis5RGptOE8rb3FwNi5mK0loV0ZRN1NUTExTcS1CU1wpbFklWlFQRycxYjhqVyFlc1wwU2RdMCtkbzhATVoyYERBZW4jSS48PztQLUxwUWtFRytiYUkjJjcqQThoJ091XlQrLyM2NFk/OCoiXmsudDkvdEclKi5YZSchUTxpYDlvO1VrJjhoOiFbYjNEZFQ4YV5WPTpXIixmcGYiTE5vM3BvIidfJSUmV2RgYVU8VWpnQWkzUHEyLjBRakQtRFFDTmlDNVw4PlwzcW9KJE9FZXMjUjtpMFQ8XGVwR1ZoSVE8bjwwNSM+PztPRmVYOjQmOyZQTElGOSMhRDY+cCNyNHNfNG87L1FjOSpTVHEvXyhUVktKWVFhOFxzM1FuY2wjMW8mSSNrJ0BHMSEuOWslQCU/Xj8qL2wzSTFzLlJEJmtKckQmbGlYR1UlXFAkQl9UUkk+YkhfNTUqKnBAMDZxNjpHKipiTF1mQm9NMlMtJicwU0woKkFvcykqRXNRc0dqdC0oTClmbjQqY2cpY0djWVRONSNtJChmQ3BKVWBgNDlgaHJ0RS5sZ2p1QkZASVlMTXBxRU4oRCI1JV1laDN1R2M6TTpiMmYxMzJjQV5KaFAwPjcjYFQ0L1djaEheLktnTycpSl9EQ2YxNjJQIiwsVSglUCxsYTZOXklzVU1KbyZiPypVZ0JhN2pxRjpLaVk/SUEpPy5JbjRIUXIzbERAYVVvWkBnUShHXEFIJjJlODl1RUItUlhwKWw7Z0VeRzA7K2pKS0IwNk5jIVhcPnJdYVZUayxRVzonNWZiVzs3O147b109OiQnUDEyLUdkPW0oJkpqbW0qO15hRj5XUSk7NnQ2VmxjOD5iM0QucSU5a0s9OGI5NyJpVGAnZXFWLi1ncjwmNnNeM3E3ZlJ0akNFRihnYVU1LEBnJlUkK3I6UiZKcjlIXEApa19aR2lMcUFhSDMtPC01bk0yS1U8Ozo0JjoncUpvPkhEPkUpMTFdO3A+Kmw0dEJPKmNSRGNjSiY8bzQkTDpMT0pTOkxUJF0uR2ZrPmZhL0VFaGgoVDpXMElsX0thRXRsUTIiYGRXJ3RkITlPTXM3OWxUZT9HIzdgREczRjY/ajImPz8pMDU0KCpjcC9kR2NZVE41I20kKGZDbz9BNk1QUCc4TzJNM20rbUdAby4uQ3VzNUBNZnFZZy8qbSQsOXFjPGYuOnMuRmtpKiRobjk0VEcqQHIwWWlEPVwtOikrVUVQdFkjW1ZfQSpyLitjLmdbUGRGOz0oSVszXzlGQWQ5Vk8kUU9jZFBQZlhqLD8vUUNKWGdKLEArcl8/IzxgV1dwXFBXJTFUUUFiby5QLFknLjsjYGZoTkRKPHVeX0c+X0NSNk0kNFZELHFMUjVwTytfQXM3XDxnVW8jQig7MVg+XiglX25sdHE0WnBfIzcvRTlyTCJUSVpnTldXLV1BTTEwVDxnWUsqYVA7XC9xRC0hLiYnYkZgcFg4cmRecHBOdThhPEp0RFlXbk42ckFPVFQkLSxYJlBBbW8pLF1xam1qNFZlUlxhUTpkTytVPzFyZklyMCUzKGZzJkpHREcpWVgyMCMsQi90VFgtV2czbTRuWTdjMGVLYU07XyM3W0pTcTE4JmRaSHVRLW1OImNDT25gKCpCUWppIWQpaShLJzFPdGhrckk5aCw3dWFcXyYsJnNtVUA+Rm9VaE1DZVprTCtAZD0waF0yOyIiblpoLlQucDBNbm1cTGZUJ185YzJYVkQ0OzsjXkw4bjRackkraSpcT1UmaEciNTMxaT4lM204aWROXUNyK0onMidTJDUjP0pSPTo+WypRSldmaiYrRjElSlwpYy88Pm0pPjNyZ0FYP1FqMjJHTG9qU1FRRU9DZV1yJzE3PEwkTWVxJEUtcE9mdFosP2dTOllrb3QtTjRbTCpsclAhSFxaXTVBJy48VFckJl0kbT0jdTBqIm9hMCtfRDU8cEVBJGRBS09Gb1plQDInYlNOQiwhLGMjOSFROSdFKGU4Y0RESz5ZYD00LmI7UjhYWl5vX1h0PWFSPDlmb05jIWtnTm9NOFMyczc5ZT9oQGlSQVNYcFhmNmBXSVYmM1BcUHFdQDFaPyRwPz9iNEEmcDUzUFklNzFDVUotQ2lhZS84SyxrKW9KUSFddUZaIytVNVNOXmxcWy1BMG5rQHJMKCdnXmVpRFZEciUoOVxoKGNFPjNKbkdZPmo/OD5tUjlkSmsnNUpzKTYkTGhHc047QTd1W1tbOTZsJiokdDBuMGJhWyxyM3RcKmk+UipkYE0nb2ZeTShIXWBhMWZyPVxBM1o9UD9aWWJzbD05aFhvO1U9TywtLFpsZG9XP1dbXjVwRDZaLTAtI0AzNVI8WVQkY3JWVGtVJlJyMzRhO1QlKCY9YTFoMmxwJDozZ3Infj5lbmRzdHJlYW0KZW5kb2JqCnhyZWYKMCAxMQowMDAwMDAwMDAwIDY1NTM1IGYgCjAwMDAwMDAwNjEgMDAwMDAgbiAKMDAwMDAwMDExMiAwMDAwMCBuIAowMDAwMDAwMjE5IDAwMDAwIG4gCjAwMDAwMDAzMzEgMDAwMDAgbiAKMDAwMDAwMDQ0NiAwMDAwMCBuIAowMDAwMDAwNjMxIDAwMDAwIG4gCjAwMDAwMDA4NTMgMDAwMDAgbiAKMDAwMDAwMDkyMSAwMDAwMCBuIAowMDAwMDAxMjI2IDAwMDAwIG4gCjAwMDAwMDEyODUgMDAwMDAgbiAKdHJhaWxlcgo8PAovSUQgCls8ZGQyM2U3YWZkOGI0ZGI2ZmU5NTVkOWY2NjZmYTg1YTk+PGRkMjNlN2FmZDhiNGRiNmZlOTU1ZDlmNjY2ZmE4NWE5Pl0KJSBSZXBvcnRMYWIgZ2VuZXJhdGVkIFBERiBkb2N1bWVudCAtLSBkaWdlc3QgKG9wZW5zb3VyY2UpCgovSW5mbyA4IDAgUgovUm9vdCA3IDAgUgovU2l6ZSAxMQo+PgpzdGFydHhyZWYKNDA1NwolJUVPRgo=',
}

def _pagina_gratis_html(p):
    bullets = ''.join(f'<li>✓ {b}</li>' for b in p['bullets'])
    return f"""<!DOCTYPE html><html lang="pt-BR" data-theme="dark"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{p['titulo']} — TechNews PRO</title>
<meta name="description" content="{p['sub']}">
<meta property="og:title" content="{p['titulo']}"><meta property="og:description" content="{p['sub']}">
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#0d0f14;color:#fff;font-family:Arial,Helvetica,sans-serif}}
.plantao{{background:#e50914;padding:14px 20px;display:flex;justify-content:space-between;align-items:center}}
.plantao b{{font-size:26px;letter-spacing:1px}}.plantao span{{color:#ffd60a;font-weight:bold;font-size:13px}}
main{{max-width:640px;margin:0 auto;padding:28px 20px 110px}}
h1{{font-size:34px;line-height:1.15;margin:10px 0}}p.sub{{color:#aab3c5;font-size:17px;line-height:1.5}}
ul{{list-style:none;padding:0}}li{{background:#171b24;border-left:4px solid #e50914;border-radius:10px;padding:13px 16px;margin:10px 0;font-size:16px}}
.btn{{display:block;text-align:center;text-decoration:none;font-weight:bold;border-radius:12px;padding:18px;font-size:19px;margin:16px 0}}
.pdf{{background:#ffd60a;color:#111}}.comprar{{background:#22c55e;color:#fff}}
.oferta{{border:2px solid #22c55e;background:#12251a;border-radius:14px;padding:20px;margin-top:26px}}
.preco{{color:#22c55e;font-size:28px;font-weight:bold}}.garantia{{color:#aab3c5;font-size:14px}}
.urgencia{{color:#ffd60a;font-style:italic}}
.sticky{{position:fixed;left:0;right:0;bottom:0;background:#0d0f14ee;padding:12px 16px}}
.sticky a{{max-width:640px;margin:0 auto}}
</style>{{{{GA4}}}}</head><body>
<div class="plantao"><b>PLANTÃO</b><span>{p['selo']} • TECHNEWS PRO</span></div>
<main>
<h1>{p['titulo']}</h1><p class="sub">{p['sub']}</p>
<a class="btn pdf" href="data:application/pdf;base64,{PDFS_GRATIS_B64[p['pdf']]}" download="{p['pdf']}">⬇ BAIXAR O PDF GRÁTIS (1 PÁGINA)</a>
<ul>{bullets}</ul>
<div class="oferta">
<p style="font-size:19px;font-weight:bold;margin-top:0">Quer o completo?</p>
<p>{p['oferta']}</p>
<p class="preco">{p['preco']}</p>
<p class="garantia">Pagamento único • Acesso imediato no e-mail • <b>7 dias de garantia</b> — não achou útil, reembolso sem burocracia.</p>
<p class="urgencia">{p['urgencia']}</p>
<a class="btn comprar" href="{p['checkout']}">QUERO O COMPLETO AGORA →</a>
</div>
</main>
<div class="sticky"><a class="btn comprar" style="margin:0" href="{p['checkout']}">{p['preco']} — GARANTIR O MEU</a></div>
<script>document.addEventListener('click',function(e){{var a=e.target.closest('a');if(!a||!window.gtag)return;
if(a.href.indexOf('pay.kiwify.com.br')>-1)gtag('event','click_checkout',{{produto:'{p['produto']}',pagina:location.pathname,link_url:a.href,transport_type:'beacon'}});
if(a.className.indexOf('pdf')>-1)gtag('event','download_pdf_gratis',{{produto:'{p['produto']}',pagina:location.pathname,transport_type:'beacon'}});}});</script>
</body></html>"""

def gerar_paginas_gratis():
    import base64 as _b64
    urls = []
    for p in PAGINAS_GRATIS:
        html = _pagina_gratis_html(p).replace('{{GA4}}', ga4_html())
        with open(p['rota'], 'w', encoding='utf-8') as f:
            f.write(html)
        with open(p['pdf'], 'wb') as f:
            f.write(_b64.b64decode(PDFS_GRATIS_B64[p['pdf']]))
        urls.append(p['rota'])
    return urls


def gerar_portal(apenas_site=False):
    brutas = []
    brutas.extend(fetch_devto_pt())
    brutas.extend(fetch_newsapi())
    brutas.extend(fetch_ibge_noticias())
    brutas.extend(fetch_spaceflight_news())
    brutas.extend(fetch_newsdata_rotativo())
    brutas.extend(fetch_rss_massa())

    todas_noticias = deduplicar_noticias(brutas)

    if len(todas_noticias) < 4:
        todas_noticias.extend(FALLBACK_NEWS)
    else:
        def _ts(n):
            d = str(n.get("date") or "")
            for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y"):
                try:
                    return datetime.strptime(d[:31].strip(), fmt).timestamp()
                except Exception:
                    continue
            return 0
        todas_noticias.sort(key=_ts, reverse=True)

    # 1. Escolhe uma notícia inédita de QUALQUER editoria para o Disparo Viral Omnichannel (Facebook/Telegram/OneSignal)
    noticia_social = escolher_noticia_inedita(todas_noticias)
    if noticia_social in todas_noticias:
        todas_noticias.remove(noticia_social)
    todas_noticias.insert(0, noticia_social)

    print("Traduzindo (PT-BR) e enriquecendo títulos/resumos com IA...")
    limite = min(len(todas_noticias), 8)
    for i in range(limite):
        todas_noticias[i] = otimizar_noticia_com_ia(todas_noticias[i])

    # Salva a notícia escolhida para o disparo social (que será roteada para o Silo correto)
    salvar_memoria_meta(todas_noticias[0].get("title", ""))
    with open(ARQUIVO_FILA_POST, "w", encoding="utf-8") as f:
        json.dump(todas_noticias[0], f, ensure_ascii=False)

    # 2. Para o Schema e Open Graph da Home, seleciona a primeira notícia de Elite (IA/Finanças/Ciência)
    noticias_elite = [n for n in todas_noticias if n.get("categoria") in ["Tecnologia", "Finanças", "Ciência"]]
    destaque_home = noticias_elite[0] if noticias_elite else todas_noticias[0]

    trending_html = ""
    for idx, art in enumerate(todas_noticias[1:6], start=1):
        trending_html += f"""
        <li>
            <a onclick="abrirReader({idx})" class="trending-item">
                <span class="trending-num">0{idx}</span>
                <span class="trending-text">{art['title']}</span>
            </a>
        </li>
        """

    agora = datetime.now(FUSO_BRASIL)
    data_fmt = agora.strftime("%d/%m/%Y às %H:%M")
    data_iso = agora.strftime("%Y-%m-%dT%H:%M:%S-03:00")
    ano_fmt = str(agora.year)
    cotacoes_html, dados_cot = obter_dados_cotacoes()
    tabela_futebol = obter_tabela_brasileirao()
    widget_futebol_html = gerar_widget_futebol_html(tabela_futebol)
    urls_materias = gerar_paginas_materias(todas_noticias, data_fmt)
    noticias_json_str = json.dumps(todas_noticias, ensure_ascii=False).replace("</", "<\\/")

    exportar_api_publica_json(todas_noticias, dados_cot, tabela_futebol, data_iso)

    lista_faqs = gerar_perguntas_faq_dinamicas(todas_noticias, dados_cot)
    faq_section_html = renderizar_bloco_faq_html(lista_faqs)
    schema_ld_home = gerar_schema_json_ld(destaque_home, dados_cot, data_iso, lista_faqs, URL_PORTAL_OFICIAL, "TechNews PRO | Terminal de IA & Mercado")

    og_img_home = destaque_home.get("img", IMAGENS_FALLBACK_CATEGORIA["Tecnologia"])

    html_index = (
        HTML_TEMPLATE_INDEX
        .replace("{og_img}", og_img_home)
        .replace("{url_portal}", URL_PORTAL_OFICIAL)
        .replace("{schema_json_ld}", schema_ld_home)
        .replace("{cotacoes_html}", cotacoes_html)
        .replace("{widget_futebol_html}", widget_futebol_html)
        .replace("{trending_section}", trending_html)
        .replace("{faq_section_html}", faq_section_html)
        .replace("{noticias_json}", noticias_json_str)
        .replace("{data_atualizacao}", data_fmt)
        .replace("{ano_atual}", ano_fmt)
        .replace("{smartlink_url}", SMARTLINK_ADSTERRA)
        .replace("{systeme_url}", SYSTEME_OPTIN_URL)
        .replace("{link_kiwify_1}", LINK_KIWIFY_1)
        .replace("{link_kiwify_2}", LINK_KIWIFY_2)
        .replace("{link_kiwify_3}", LINK_KIWIFY_3)
        .replace("{onesignal_id}", ONESIGNAL_APP_ID)
        .replace("{barra_seguir}", barra_seguir_html())
        .replace("{ga4}", ga4_html())
    )

    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html_index)

    gerar_hub_ia(todas_noticias, dados_cot, cotacoes_html, data_fmt, data_iso, ano_fmt, lista_faqs, faq_section_html)
    gerar_pagina_cotacoes(dados_cot, cotacoes_html, data_fmt, data_iso, ano_fmt, lista_faqs, faq_section_html)
    gerar_pagina_dolar_hoje(dados_cot, data_fmt, data_iso, ano_fmt, lista_faqs, faq_section_html)
    gerar_pagina_futebol(tabela_futebol, todas_noticias, dados_cot, data_fmt, data_iso, ano_fmt, lista_faqs)
    urls_extras = gerar_paginas_programaticas(todas_noticias, dados_cot, data_fmt, data_iso, ano_fmt, lista_faqs)
    gerar_sitemap_xml(urls_extras + urls_materias + gerar_paginas_vendas() + gerar_paginas_gratis())
    gerar_rss(todas_noticias)
    garantir_verificacao_google()

    print("✅ Ecossistema v10.4 Master Auditado Linha por Linha gerado com sucesso!")

    if not apenas_site:
        disparar_redes_omnichannel(todas_noticias[0])

if __name__ == "__main__":
    if "--gerar-site" in sys.argv:
        gerar_portal(apenas_site=True)
    elif "--postar-redes" in sys.argv or "--postar-meta" in sys.argv:
        noticia_pronta = None
        if os.path.exists(ARQUIVO_FILA_POST):
            try:
                with open(ARQUIVO_FILA_POST, "r", encoding="utf-8") as f:
                    noticia_pronta = json.load(f)
            except:
                pass
        if not noticia_pronta:
            noticia_pronta = FALLBACK_NEWS[0]
        disparar_redes_omnichannel(noticia_pronta)
    else:
        gerar_portal(apenas_site=False)
