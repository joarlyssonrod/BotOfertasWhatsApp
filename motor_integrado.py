import os
import sys
import json
import time
import random
import re

# Importa nossos módulos locais
from garimpeiro import buscar_promocoes, buscar_ofertas_do_dia
from amazon_scraper import buscar_promocoes_amazon, buscar_ofertas_do_dia_amazon
from magalu_scraper import buscar_promocoes_magalu, buscar_ofertas_do_dia_magalu
from shopee_api import buscar_promocoes_shopee, buscar_ofertas_do_dia_shopee
from promobit_scraper import buscar_ofertas_promobit
from categorizador import categorizar_produto
from bot_afiliado import gerar_link_bot, validar_link_final_oferta
from whatsapp_sender import WhatsAppSender
from gerador_vitrine import atualizar_vitrine_html, LINK_GRUPO_WHATSAPP

# Configura o stdout para UTF-8 no Windows
sys.stdout.reconfigure(encoding='utf-8')

HISTORICO_FILE = "historico_envios.json"

# =========================================================
# CONFIGURAÇÕES DO BOT
# =========================================================
# Modos de Busca:
# "OFERTAS_DO_DIA" -> Garimpa as páginas oficiais de Ofertas do Dia / Destaques
# "TERMOS_ESPECIFICOS" -> Busca termos específicos configurados na lista TERMOS_BUSCA
MODO_DE_BUSCA = "OFERTAS_DO_DIA"
#MODO_DE_BUSCA = "TERMOS_ESPECIFICOS"

# Lojas ativas para busca:
BUSCAR_NO_MERCADO_LIVRE = True
BUSCAR_NA_AMAZON = True
BUSCAR_NA_MAGALU = True
BUSCAR_NA_SHOPEE = True
BUSCAR_NO_PROMOBIT = True

# Se True, no modo OFERTAS_DO_DIA, o bot só envia ofertas que contêm algum termo da lista TERMOS_BUSCA.
# Se False, envia qualquer boa oferta encontrada nas páginas de ofertas do dia.
FILTRAR_OFERTAS_DO_DIA_POR_TERMOS = False

# Limite máximo de ofertas que serão postadas nesta execução (evita spam em execuções de 2 em 2 horas)
LIMITE_MENSAGENS_POR_RODADA = 5

# Desconto mínimo para aceitar uma oferta (%)
DESCONTO_MINIMO_GERAL = 19

# Palavras-chave bloqueadas no título do produto (case-insensitive) para evitar spam de figurinhas, adesivos etc.
BLACKLIST_TITULOS = [
    "figurinha", "figurinhas", "album da copa", "álbum da copa", 
    "envelopes copa", "adesivo dtf", "porta figurinha"
]

# Configuração de envio do WhatsApp:
# Se True, envia todas as ofertas para um único grupo/canal unificado.
# Se False, envia para grupos separados por categoria (Moda, Games, Fitness, Informática, Geral).
UNIFICAR_GRUPOS = True
GRUPO_UNICO_NOME = "Ofertas - Geral"  # Nome do grupo/canal unificado no WhatsApp


# Termos específicos (usados apenas se MODO_DE_BUSCA = "TERMOS_ESPECIFICOS")
TERMOS_BUSCA = [
    # Tecnologia & Hardware
    {"termo": "Console PlayStation® 5 Slim", "desconto_minimo": 10},
    {"termo": "Controle PlayStation 5", "desconto_minimo": 20},
    {"termo": "Console Xbox Series X", "desconto_minimo": 8},
    {"termo": "Console Xbox Series S", "desconto_minimo": 8},
    {"termo": "Controle para Xbox Series S", "desconto_minimo": 20},
    {"termo": "Processador Ryzen 5 AM4", "desconto_minimo": 15},
    {"termo": "Processador Intel i5", "desconto_minimo": 15},
    {"termo": "Placa de vídeo NVIDIA RTX", "desconto_minimo": 20},
    {"termo": "Placa de vídeo AMD RX", "desconto_minimo": 20},
    {"termo": "Placa mãe AM4", "desconto_minimo": 10},
    {"termo": "Placa mãe LGA1700", "desconto_minimo": 10},
    {"termo": "Memoria RAM", "desconto_minimo": 12},
    {"termo": "Fonte 80 Plus", "desconto_minimo": 10},
    {"termo": "Gabinete Gamer", "desconto_minimo": 10},
    {"termo": "Mousepad", "desconto_minimo": 10},
    {"termo": "Teclado gamer", "desconto_minimo": 10},
    {"termo": "Water Cooler", "desconto_minimo": 10},
    {"termo": "Monitor Gamer 144Hz", "desconto_minimo": 12},
    {"termo": "Teclado mecânico", "desconto_minimo": 15},
    {"termo": "Mouse gamer", "desconto_minimo": 15},
    {"termo": "Notebook i5", "desconto_minimo": 10},
    {"termo": "Notebook Gamer ryzen 5", "desconto_minimo": 20},
    {"termo": "Tablet", "desconto_minimo": 25},
    {"termo": "Gabinete Gamer", "desconto_minimo": 10},
    {"termo": "Water Cooler RGB", "desconto_minimo": 10},
    {"termo": "Fan ARGB", "desconto_minimo": 10},
    {"termo": "Impressora", "desconto_minimo": 10},
    {"termo": "Mesa para PC", "desconto_minimo": 15},
    {"termo": "suporte para notebook", "desconto_minimo": 15},
    {"termo": "suporte para monitor", "desconto_minimo": 15},
    {"termo": "Cadeira ergonomica", "desconto_minimo": 12},
    #{"termo": "jogo de chaves computador celular", "desconto_minimo": 30},
    #{"termo": "jogo de chaves eletrico computador celular", "desconto_minimo": 30},
    
    # Eletrônicos & Smart Home
    {"termo": "Celular Xiaomi", "desconto_minimo": 12},
    {"termo": "Smartphone Xiaomi", "desconto_minimo": 12},
    {"termo": "Samsung NFC 8GB RAM", "desconto_minimo": 12},
    {"termo": "Samsung NFC 8GB RAM 256GB", "desconto_minimo": 12},
    {"termo": "Smartphone 12GB RAM NFC", "desconto_minimo": 12},
    {"termo": "Relógio inteligente", "desconto_minimo": 15},
    {"termo": "Relógio samsung", "desconto_minimo": 20},
    {"termo": "Smartwatch samsung galaxy", "desconto_minimo": 20},
    {"termo": "Smartwatch NFC", "desconto_minimo": 20},
    {"termo": "Fone de ouvido bluetooth", "desconto_minimo": 15},
    {"termo": "Smart TV", "desconto_minimo": 10},
    {"termo": "Fire TV Stick", "desconto_minimo": 12},
    {"termo": "Roku Streaming Stick", "desconto_minimo": 12},
    {"termo": "Caixa de Som Bluetooth", "desconto_minimo": 25},
    {"termo": "Pote de vidro", "desconto_minimo": 30},
    {"termo": "Echo Dot", "desconto_minimo": 15},
    
    # Eletrodomésticos & Eletroportáteis
    {"termo": "Geladeira 220v", "desconto_minimo": 10},
    {"termo": "Aspirador de pó 220v", "desconto_minimo": 15},
    {"termo": "Fritadeira Airfryer 220v", "desconto_minimo": 25},
    {"termo": "Ventilador 220v", "desconto_minimo": 10},
    {"termo": "Cafeteira 220v", "desconto_minimo": 15},
    {"termo": "Ar condicionado 220v", "desconto_minimo": 10},
    {"termo": "Secador de cabelo 220v", "desconto_minimo": 15},
    {"termo": "Microondas 220v", "desconto_minimo": 15},
    {"termo": "Sanduicheira 220v", "desconto_minimo": 30},
    {"termo": "Purificador de água 220v", "desconto_minimo": 25},
    {"termo": "lavadora de alta pressao 220v", "desconto_minimo": 50},
    {"termo": "Panela elétrica de pressão 220v", "desconto_minimo": 25},
    {"termo": "Panela elétrica de arroz 220v", "desconto_minimo": 25},
    {"termo": "Fogão Inox 220v", "desconto_minimo": 25},
    {"termo": "Fogão cooktop 220v", "desconto_minimo": 25},
    {"termo": "Chapinha 220v", "desconto_minimo": 25},
    {"termo": "Maquina de Lavar 220v", "desconto_minimo": 25},
    #{"termo": "Parafusadeira", "desconto_minimo": 50},
    #{"termo": "Furadeira", "desconto_minimo": 50},
    #{"termo": "Mixer", "desconto_minimo": 90},
    {"termo": "Máquina de barbear 220v", "desconto_minimo": 15},
    {"termo": "Ferro eletrico vapor 220v", "desconto_minimo": 15},
    {"termo": "Aparador de pelos 220v", "desconto_minimo": 15},
    
    # Fitness, Saúde & Suplementos
    {"termo": "Whey protein", "desconto_minimo": 15},
    {"termo": "Creatina", "desconto_minimo": 15},
    {"termo": "Bicicleta ergométrica", "desconto_minimo": 40},
    {"termo": "Garrafa academia", "desconto_minimo": 15},
    {"termo": "Multivitaminico", "desconto_minimo": 20},
    {"termo": "Magnesio", "desconto_minimo": 10},
    {"termo": "Complexo B", "desconto_minimo": 17},
    
    # Beleza & Cuidado Pessoal
    {"termo": "Perfume Natura", "desconto_minimo": 15},
    {"termo": "Perfume Boticario", "desconto_minimo": 15},
    {"termo": "Perfume masculino", "desconto_minimo": 15},
    {"termo": "Perfume feminino", "desconto_minimo": 15},
    {"termo": "Protetor solar facial", "desconto_minimo": 15},
    {"termo": "Hidratante facial", "desconto_minimo": 15},
    {"termo": "Hidratante corporal Natura", "desconto_minimo": 15},
    {"termo": "Shampoo e condicionador", "desconto_minimo": 20},
    {"termo": "Body Splash", "desconto_minimo": 15},
    {"termo": "Sabonete líquido facial", "desconto_minimo": 15},
    
    # Moda, Calçados & Utilitários
    {"termo": "Camisa dryfit", "desconto_minimo": 15},
    {"termo": "Camiseta masculina", "desconto_minimo": 15},
    {"termo": "Short fitness", "desconto_minimo": 25},
    {"termo": "Bolsa feminina", "desconto_minimo": 15},
    {"termo": "Mochila", "desconto_minimo": 20},
    {"termo": "Roupa de academia", "desconto_minimo": 15},
    {"termo": "Tênis", "desconto_minimo": 20},
    {"termo": "Kit de meias", "desconto_minimo": 20},
    {"termo": "Chinelo", "desconto_minimo": 20},
    {"termo": "Kit Cuecas Boxer", "desconto_minimo": 15},
    {"termo": "Camisa adidas de time", "desconto_minimo": 20},
    {"termo": "Colcha de cama casal", "desconto_minimo": 15},
    {"termo": "Cortina", "desconto_minimo": 20},
    {"termo": "Copo térmico", "desconto_minimo": 15},
    
    # Games & Acessórios
    {"termo": "Nintendo Switch OLED", "desconto_minimo": 10},
    {"termo": "Nintendo Switch Lite", "desconto_minimo": 10},
    {"termo": "Jogo PS5 mídia física", "desconto_minimo": 15},
    {"termo": "Pilha recarregável Duracell", "desconto_minimo": 20},
    {"termo": "Carregador de pilhas", "desconto_minimo": 15},
    
    # Áudio & Acessórios
    {"termo": "Caixa de som JBL", "desconto_minimo": 15},
    {"termo": "Fone de ouvido QCY bluetooth", "desconto_minimo": 20},
    {"termo": "Fone JBL bluetooth", "desconto_minimo": 20},
    {"termo": "Carregador portátil Baseus", "desconto_minimo": 15},
    {"termo": "Carregador rápido Baseus USB-C", "desconto_minimo": 20},
    {"termo": "SSD M.2 NVMe 1TB", "desconto_minimo": 15},
    
    # Smart Home, Eletrodomésticos & Casa
    {"termo": "Robô aspirador de pó", "desconto_minimo": 20},
    {"termo": "Lava e Seca 220v", "desconto_minimo": 12},
    {"termo": "Fechadura digital Intelbras", "desconto_minimo": 15},
    {"termo": "MOP Giratório", "desconto_minimo": 25},
    {"termo": "Jogo de panelas Tramontina", "desconto_minimo": 20},
    {"termo": "Lâmpada Inteligente Smart", "desconto_minimo": 20},
    
    # Suplementação & Fitness
    {"termo": "Whey Protein Max Titanium", "desconto_minimo": 15},
    {"termo": "Whey Protein Integralmedica", "desconto_minimo": 15},
    {"termo": "Pré treino Égide", "desconto_minimo": 15}
]
# =========================================================

def carregar_historico():
    """Carrega o histórico de envios locais para evitar duplicidades e normaliza registros antigos"""
    historico = []
    if os.path.exists(HISTORICO_FILE):
        try:
            with open(HISTORICO_FILE, "r", encoding="utf-8") as f:
                dados = json.load(f)
                if isinstance(dados, list):
                    for item in dados:
                        if isinstance(item, str):
                            item_id = obter_id_unico(item)
                            historico.append({
                                "id": item_id,
                                "link_bruto": item if item.startswith("http") else "",
                                "titulo": "",
                                "preco": 0.0,
                                "timestamp": os.path.getmtime(HISTORICO_FILE) if os.path.exists(HISTORICO_FILE) else time.time(),
                                "expirado": False
                            })
                        elif isinstance(item, dict):
                            if "id" not in item:
                                item["id"] = obter_id_unico(item)
                            if "timestamp" not in item:
                                item["timestamp"] = time.time()
                            if "expirado" not in item:
                                item["expirado"] = False
                            historico.append(item)
        except Exception as e:
            print(f"⚠️ Erro ao carregar histórico: {e}. Retornando lista vazia.")
            return []
    return historico

def salvar_historico(historico):
    """Salva o histórico atualizado em arquivo JSON"""
    with open(HISTORICO_FILE, "w", encoding="utf-8") as f:
        json.dump(historico, f, indent=4, ensure_ascii=False)

def obter_id_unico(item_or_url):
    """
    Retorna uma string identificadora única para o produto.
    ASIN para Amazon, MLB ID para Mercado Livre, ID numérico/hash para Magalu.
    Se não conseguir identificar, retorna a própria URL limpa como fallback.
    Aceita tanto uma string URL quanto um dicionário contendo o item.
    """
    if isinstance(item_or_url, dict):
        if "itemId" in item_or_url and item_or_url.get("itemId"):
            return f"SHOPEE_{item_or_url['itemId']}"
        url = item_or_url.get("link_bruto", "")
    else:
        url = item_or_url
        
    url_limpa = url.strip() if url else ""
    if not url_limpa:
        return ""
    
    # 1. AMAZON
    if "amazon.com" in url_limpa:
        asin_match = re.search(r'/(?:dp|gp/product)/([A-Z0-9]{10})', url_limpa, re.IGNORECASE)
        if asin_match:
            return f"AMAZON_{asin_match.group(1).upper()}"
            
    # 2. MERCADO LIVRE
    elif "mercadolivre.com" in url_limpa or "mercadolibre.com" in url_limpa:
        ml_match = re.search(r'(MLB[U]?[-]?\d+)', url_limpa, re.IGNORECASE)
        if ml_match:
            return f"ML_{ml_match.group(1).replace('-', '').upper()}"
            
    # 3. MAGAZINE LUIZA / MAGAZINE VOCE
    elif "magazineluiza.com" in url_limpa or "magazinevoce.com" in url_limpa:
        magalu_match = re.search(r'/(?:p|divulgador/oferta)/([a-zA-Z0-9]+)', url_limpa)
        if magalu_match:
            return f"MAGALU_{magalu_match.group(1).upper()}"
            
    # 4. SHOPEE
    elif "shopee.com" in url_limpa:
        # Padrões comuns: /product/shopId/itemId, /opaanlp/shopId/itemId, -i.shopId.itemId ou s.shopee.com.br/hash
        shopee_match = re.search(r'/(?:product|opaanlp)/(\d+)/(\d+)', url_limpa)
        if shopee_match:
            return f"SHOPEE_{shopee_match.group(2)}"
        shopee_match2 = re.search(r'-i\.(\d+)\.(\d+)', url_limpa)
        if shopee_match2:
            return f"SHOPEE_{shopee_match2.group(2)}"
        # Captura o hash do link curto se for s.shopee.com.br
        shopee_short = re.search(r's\.shopee\.com\.br/([a-zA-Z0-9]+)', url_limpa)
        if shopee_short:
            return f"SHOPEE_{shopee_short.group(1)}"
            
    # 5. ALIEXPRESS
    elif "aliexpress.com" in url_limpa:
        aliexpress_match = re.search(r'/item/(\d+)\.html', url_limpa)
        if aliexpress_match:
            return f"ALIEXPRESS_{aliexpress_match.group(1)}"
            
    return url_limpa.split("?")[0].split("#")[0]

def gerar_chamada_persuasiva(titulo, desconto, preco_atual, menor_preco=False, vendas=0):
    """Cria um gancho chamativo estilo 'Achadinhos' no topo da mensagem para aumentar cliques"""
    if menor_preco:
        return "🚨 *MENOR PREÇO HISTÓRICO REGISTRADO!* 🚨"
    if vendas and vendas >= 1000:
        return f"🏆 *CAMPEÃO DE VENDAS (+{vendas} vendidos)!*"
    if desconto >= 50:
        return "😱 *METADE DO PREÇO! DESCONTAÇO INSANO:*"
    if preco_atual <= 35:
        return "🪙 *ACHADINHO BARATINHO QUE VALE CADA CENTAVO:*"
    if desconto >= 35:
        return "⚡ *CAIU MUITO! OFERTA RELÂMPAGO:*"
    chamadas = [
        "🔥 *ACHADINHO EM PROMOÇÃO! OLHA ESSE PREÇO:*",
        "🎯 *OPORTUNIDADE! BAIXOU AGORA:*",
        "💥 *SUPER OFERTA LIBERADA:*"
    ]
    return random.choice(chamadas)

def formatar_mensagem_oferta(titulo, preco_original, preco_atual, desconto, link_afiliado, cupom=None, menor_preco=False, vendas=0):
    """Gera o texto formatado para envio no WhatsApp com visual persuasivo e link de convite"""
    chamada = gerar_chamada_persuasiva(titulo, desconto, preco_atual, menor_preco, vendas)
    msg = f"{chamada}\n\n"
    msg += f"🛍️ *{titulo}*\n\n"
    
    if preco_original > preco_atual:
        msg += f"❌ De: ~R$ {preco_original:.2f}~\n"
        
    msg += f"💰 *Por apenas: R$ {preco_atual:.2f}* 🔥\n"
    msg += f"📉 *Economia de {desconto}% OFF*\n"
    
    if cupom:
        msg += f"🏷️ *Use o Cupom:* `{cupom}`\n"
        
    msg += f"\n🛒 *Pegue o seu aqui:* {link_afiliado}\n\n"
    msg += f"📲 _Convide amigos pro grupo VIP:_ {LINK_GRUPO_WHATSAPP}\n"
    msg += "⚠️ _Promoção sujeita a acabar a qualquer momento._"
    return msg

def baixar_imagem(url, caminho_destino):
    """Baixa uma imagem de uma URL (usando curl_cffi com fallback para requests), converte para JPG RGB via PIL e salva localmente."""
    if not url or not isinstance(url, str) or not url.startswith("http"):
        return False
    import io
    from PIL import Image

    # Tenta versão em maior resolução na Magalu (800x560) mantendo a original como fallback
    urls_tentativa = []
    if "a-static.mlcdn.com.br/280x210/" in url:
        urls_tentativa.append(url.replace("/280x210/", "/800x560/"))
    urls_tentativa.append(url)

    # Define Referer compatível com o domínio da imagem para evitar bloqueio 403
    referer = "https://www.google.com/"
    u_low = url.lower()
    if "mlcdn.com.br" in u_low or "magalu" in u_low:
        referer = "https://www.magazinevoce.com.br/"
    elif "promobit.com.br" in u_low:
        referer = "https://www.promobit.com.br/"
    elif "media-amazon.com" in u_low:
        referer = "https://www.amazon.com.br/"
    elif "mlstatic.com" in u_low:
        referer = "https://www.mercadolivre.com.br/"
    elif "shopee.com.br" in u_low or "susercontent.com" in u_low:
        referer = "https://shopee.com.br/"

    # Importante: NÃO pedir image/avif no Accept, pois Pillow padrão nem sempre decodifica AVIF
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "image/webp,image/apng,image/jpeg,image/png,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        "Referer": referer,
        "Sec-Fetch-Dest": "image",
        "Sec-Fetch-Mode": "no-cors",
        "Sec-Fetch-Site": "cross-site",
    }

    try:
        from curl_cffi import requests as cffi_requests
    except Exception:
        cffi_requests = None
    import requests as std_requests
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    ultimo_erro = None
    for url_atual in urls_tentativa:
        metodos = []
        if cffi_requests:
            metodos.append(("curl_cffi", lambda u=url_atual: cffi_requests.get(u, headers=headers, impersonate="chrome", timeout=12, verify=False)))
        metodos.append(("requests", lambda u=url_atual: std_requests.get(u, headers=headers, timeout=12, verify=False)))

        for nome_metodo, fn in metodos:
            try:
                resp = fn()
                if resp.status_code != 200 or not resp.content:
                    ultimo_erro = f"{nome_metodo} HTTP {resp.status_code}"
                    continue

                ctype = (resp.headers.get("content-type") or "").lower()
                if "text/html" in ctype or "application/json" in ctype:
                    ultimo_erro = f"{nome_metodo} retornou {ctype}"
                    continue

                img = Image.open(io.BytesIO(resp.content))
                if img.mode in ("RGBA", "LA", "P"):
                    bg = Image.new("RGB", img.size, (255, 255, 255))
                    if img.mode == "P":
                        img = img.convert("RGBA")
                    bg.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
                    img = bg
                else:
                    img = img.convert("RGB")

                img.save(caminho_destino, format="JPEG", quality=92)
                if os.path.exists(caminho_destino) and os.path.getsize(caminho_destino) > 0:
                    return True
            except Exception as e:
                ultimo_erro = f"{nome_metodo}: {e}"
                continue

    print(f"🚨 Falha ao baixar/converter imagem ({url}): {ultimo_erro}")
    return False

def atende_filtro_termos(titulo):
    """Retorna True se o titulo do produto contiver algum dos termos especificos configurados"""
    titulo_lower = titulo.lower()
    for busca in TERMOS_BUSCA:
        termo = busca["termo"].lower()
        if termo in titulo_lower:
            return True
    return False

def contem_palavra_bloqueada(titulo):
    """Retorna True se o título contiver alguma palavra da BLACKLIST_TITULOS"""
    titulo_lower = titulo.lower()
    for palavra in BLACKLIST_TITULOS:
        if palavra.lower() in titulo_lower:
            return True
    return False

def calcular_similaridade_palavras(set1, set2):
    if not set1 or not set2:
        return 0.0
    intersecao = set1.intersection(set2)
    uniao = set1.union(set2)
    return len(intersecao) / len(uniao)

def eh_duplicado_recente(titulo, historico, seen_titles, limite_horas=24, threshold=0.7):
    """
    Verifica se um produto muito similar já foi postado recentemente no histórico
    ou já foi selecionado na rodada atual.
    """
    import time
    agora = time.time()
    limite_segundos = limite_horas * 3600
    
    palavras_novas = obter_palavras_chave(titulo)
    if len(palavras_novas) < 3:  # Evita falsos positivos com títulos curtíssimos
        return False
        
    # 1. Verifica na rodada atual
    for t in seen_titles:
        palavras_seen = obter_palavras_chave(t)
        if calcular_similaridade_palavras(palavras_novas, palavras_seen) > threshold:
            return True
            
    # 2. Verifica no histórico recente
    for h in historico:
        if not isinstance(h, dict) or not h.get("titulo"):
            continue
            
        t_envio = h.get("timestamp", 0)
        # Ignora registros antigos (ex: postados há mais de limite_horas)
        if agora - t_envio > limite_segundos:
            continue
            
        palavras_hist = obter_palavras_chave(h["titulo"])
        if calcular_similaridade_palavras(palavras_novas, palavras_hist) > threshold:
            return True
            
    return False

def adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico):
    """
    Tenta adicionar uma oferta à lista de ofertas encontradas se ela passar em todas as validações
    (duplicados de ID, link, blacklist e similaridade de título recente).
    """
    item_id = obter_id_unico(item)
    if not item_id:
        return False
        
    # 1. Validações básicas de ID e Link
    if item_id in historico_ids or item_id in seen_ids or item.get("link_bruto") in historico_links:
        return False
        
    # 2. Validação de Blacklist de palavras-chave
    if contem_palavra_bloqueada(item["titulo"]):
        print(f"🚫 [Filtro Blacklist] Ignorando item bloqueado: '{item['titulo'][:50]}...'")
        return False
        
    # 3. Validação de Duplicidade recente por título similar
    if eh_duplicado_recente(item["titulo"], historico, seen_titles):
        print(f"🚫 [Filtro Duplicado] Ignorando item muito similar já enviado recentemente: '{item['titulo'][:50]}...'")
        return False
        
    # Se passou em tudo, adiciona e marca como visto
    seen_ids.add(item_id)
    seen_titles.add(item["titulo"])
    
    # Categoriza o produto
    item["categoria"] = categorizar_produto(item["titulo"])
    ofertas_encontradas.append(item)
    return True


def obter_palavras_chave(titulo):
    """Remove caracteres especiais e extrai palavras-chave significativas"""
    palavras = re.findall(r'[a-zA-Z0-9]{3,}', titulo.lower())
    stop_words = {"com", "para", "sem", "pro", "plus", "new", "lite", "azul", "preto", "branco", "cinza", "verde", "rosa", "vermelho", "bivolt", "110v", "220v"}
    return set([p for p in palavras if p not in stop_words])

def encontrar_preco_minimo_historico(item_id, titulo, historico):
    """Varre o histórico para encontrar o menor preço do produto por ID ou título similar"""
    preco_min = float('inf')
    palavras_item = obter_palavras_chave(titulo)
    
    for h in historico:
        if not isinstance(h, dict):
            continue
            
        # 1. Match exato por ID
        if h.get("id") == item_id:
            preco = h.get("preco", 0)
            if 0 < preco < preco_min:
                preco_min = preco
            continue
            
        # 2. Match por similaridade de título (intersecção de palavras-chave)
        h_titulo = h.get("titulo", "")
        if h_titulo:
            palavras_h = obter_palavras_chave(h_titulo)
            if palavras_item and palavras_h:
                comum = palavras_item.intersection(palavras_h)
                total = max(len(palavras_item), len(palavras_h))
                if len(comum) / total >= 0.60:
                    preco = h.get("preco", 0)
                    if 0 < preco < preco_min:
                        preco_min = preco
                        
    return preco_min

def checar_pagina_produto(page, url, preco_original_envio):
    """
    Navega em uma página de produto e verifica se a oferta expirou ou preço subiu.
    """
    url_lower = url.lower()
    
    # Verifica erro geral / página não encontrada
    try:
        title = page.title().lower()
        if "página não encontrada" in title or "404" in title or "error" in title:
            return True, None, "página não encontrada / 404"
    except:
        pass
        
    # 1. MERCADO LIVRE
    if "mercadolivre.com" in url_lower or "mercadolibre.com" in url_lower:
        # Primeiro, verifica se fomos redirecionados para captcha ou verificação de conta
        try:
            current_url = page.url.lower()
            if "account-verification" in current_url or "captcha" in current_url or "/sec/" in current_url:
                print(f"⚠️ [Verificador] Mercado Livre exigiu verificação na URL: {page.url}")
                return False, None, "bloqueio_verificacao"
        except Exception as e:
            print(f"⚠️ [Verificador] Erro ao checar URL da página: {e}")
            
        # Aguarda a renderização de algum elemento chave de status (botão comprar, fora de estoque ou pausado)
        try:
            status_locator = page.locator(".ui-pdp-actions__button, .ui-pdp-buybox__out-of-stock, p.ui-pdp-color--BLACK:has-text('Anúncio pausado')").first
            status_locator.wait_for(state="attached", timeout=3000)
        except:
            pass

        try:
            paused = page.locator("p.ui-pdp-color--BLACK:has-text('Anúncio pausado')").is_visible()
            out_of_stock = page.locator(".ui-pdp-buybox__out-of-stock").is_visible()
            buy_btn = page.locator(".ui-pdp-actions__button").first
            no_buy_button = not buy_btn.is_visible() or buy_btn.get_attribute("disabled") is not None
            
            if paused or out_of_stock or no_buy_button:
                # Double-check se fomos redirecionados para captcha ou verificação de conta
                try:
                    current_url = page.url.lower()
                    if "account-verification" in current_url or "captcha" in current_url or "/sec/" in current_url:
                        print(f"⚠️ [Verificador] Mercado Livre exigiu verificação na URL (double-check): {page.url}")
                        return False, None, "bloqueio_verificacao"
                except:
                    pass
                return True, None, "fora de estoque/anúncio pausado"
                
            meta_price = page.locator('meta[itemprop="price"]').first.get_attribute("content")
            if not meta_price:
                meta_price = page.locator('meta[property="product:price:amount"]').first.get_attribute("content")
            
            preco_atual = None
            if meta_price:
                try:
                    preco_atual = float(meta_price)
                except ValueError:
                    pass
            
            if preco_atual is None:
                price_fraction_elem = page.locator(".ui-pdp-price__part .andes-money-amount__fraction").first
                if price_fraction_elem.is_visible():
                    price_str = price_fraction_elem.text_content().replace(".", "")
                    cents_elem = page.locator(".ui-pdp-price__part .andes-money-amount__cents").first
                    if cents_elem.is_visible():
                        price_str += f".{cents_elem.text_content()}"
                    try:
                        preco_atual = float(price_str)
                    except ValueError:
                        pass
            
            if preco_atual is not None:
                if preco_atual > preco_original_envio * 1.05:
                    return True, preco_atual, f"preço subiu para R$ {preco_atual:.2f}"
                return False, preco_atual, "ok"
                
        except Exception as e:
            print(f"⚠️ [Verificador] Erro ao checar Mercado Livre: {e}")
            
    # 2. AMAZON
    elif "amazon.com" in url_lower:
        try:
            out_of_stock_selectors = [
                "#outOfStock", 
                "#availability:has-text('Não disponível')",
                "#availability:has-text('Fora de estoque')",
                "#availability:has-text('Não temos previsão')",
                "#availability:has-text('indisponível')"
            ]
            for sel in out_of_stock_selectors:
                if page.locator(sel).first.is_visible():
                    return True, None, "fora de estoque"
            
            price_selectors = [
                "#corePrice_feature_div .a-price .a-offscreen",
                ".a-price.apexPriceToPay .a-offscreen",
                ".priceToPay .a-offscreen",
                "span.a-price .a-offscreen",
                "#priceblock_ourprice",
                "#priceblock_dealprice"
            ]
            
            preco_atual = None
            for sel in price_selectors:
                el = page.locator(sel).first
                if el.is_visible():
                    price_text = el.text_content()
                    if price_text:
                        price_clean = price_text.replace("R$", "").strip().replace(".", "").replace(",", ".")
                        try:
                            preco_atual = float(price_clean)
                            break
                        except ValueError:
                            pass
                            
            if preco_atual is not None:
                if preco_atual > preco_original_envio * 1.05:
                    return True, preco_atual, f"preço subiu para R$ {preco_atual:.2f}"
                return False, preco_atual, "ok"
                
        except Exception as e:
            print(f"⚠️ [Verificador] Erro ao checar Amazon: {e}")
            
    # 3. MAGAZINE LUIZA
    elif "magazineluiza.com" in url_lower or "magazinevoce.com" in url_lower:
        try:
            unavailable = page.locator("[data-testid='product-unavailable']").is_visible() or page.locator("text='indisponível'").first.is_visible()
            if unavailable:
                return True, None, "fora de estoque/indisponível"
                
            price_selectors = [
                "[data-testid='price-value']",
                ".price-template",
                ".priceToPay"
            ]
            preco_atual = None
            for sel in price_selectors:
                el = page.locator(sel).first
                if el.is_visible():
                    price_text = el.text_content()
                    if price_text:
                        match = re.search(r'R\$\s*([\d\.,]+)', price_text)
                        if match:
                            price_clean = match.group(1).replace(".", "").replace(",", ".")
                        else:
                            price_clean = price_text.replace("R$", "").strip().replace(".", "").replace(",", ".")
                        try:
                            preco_atual = float(price_clean)
                            break
                        except ValueError:
                            pass
                            
            if preco_atual is not None:
                if preco_atual > preco_original_envio * 1.05:
                    return True, preco_atual, f"preço subiu para R$ {preco_atual:.2f}"
                return False, preco_atual, "ok"
                
        except Exception as e:
            print(f"⚠️ [Verificador] Erro ao checar Magalu: {e}")
            
    # 4. SHOPEE
    elif "shopee.com" in url_lower:
        try:
            unavailable = page.locator("text='esgotado'").first.is_visible() or page.locator("text='indisponível'").first.is_visible()
            if unavailable:
                return True, None, "esgotado/indisponível"
                
            price_el = page.locator(".pmmxdd").first
            if not price_el.is_visible():
                price_el = page.locator("span:has-text('R$')").first
                
            preco_atual = None
            if price_el.is_visible():
                price_text = price_el.text_content()
                if price_text:
                    match = re.search(r'R\$\s*([\d\.,]+)', price_text)
                    if match:
                        price_clean = match.group(1).replace(".", "").replace(",", ".")
                        try:
                            preco_atual = float(price_clean)
                        except ValueError:
                            pass
                            
            if preco_atual is not None:
                if preco_atual > preco_original_envio * 1.05:
                    return True, preco_atual, f"preço subiu para R$ {preco_atual:.2f}"
                return False, preco_atual, "ok"
                
        except Exception as e:
            print(f"⚠️ [Verificador] Erro ao checar Shopee: {e}")
            
    # 5. ALIEXPRESS
    elif "aliexpress.com" in url_lower:
        try:
            unavailable = page.locator("text='esgotado'").first.is_visible() or page.locator("text='indisponível'").first.is_visible() or page.locator("text='out of stock'").first.is_visible()
            if unavailable:
                return True, None, "esgotado/indisponível"
                
            # Tenta meta tags primeiro
            meta_price = page.locator('meta[itemprop="price"]').first.get_attribute("content")
            if not meta_price:
                meta_price = page.locator('meta[property="og:price:amount"]').first.get_attribute("content")
                
            preco_atual = None
            if meta_price:
                try:
                    preco_atual = float(meta_price)
                except ValueError:
                    pass
                    
            if preco_atual is None:
                price_selectors = [
                    ".product-price-value",
                    ".uniform-banner-box-price",
                    ".price--current",
                    ".product-price"
                ]
                for sel in price_selectors:
                    el = page.locator(sel).first
                    if el.is_visible():
                        price_text = el.text_content()
                        if price_text:
                            match = re.search(r'R\$\s*([\d\.,]+)', price_text)
                            if match:
                                price_clean = match.group(1).replace(".", "").replace(",", ".")
                            else:
                                price_clean = price_text.replace("R$", "").strip().replace(".", "").replace(",", ".")
                            try:
                                preco_atual = float(price_clean)
                                break
                            except ValueError:
                                pass
                                
            if preco_atual is not None:
                if preco_atual > preco_original_envio * 1.05:
                    return True, preco_atual, f"preço subiu para R$ {preco_atual:.2f}"
                return False, preco_atual, "ok"
                
        except Exception as e:
            print(f"⚠️ [Verificador] Erro ao checar AliExpress: {e}")
            
    return False, None, "não pôde determinar"

def checar_e_alertar_expirados(whatsapp, historico):
    """
    Verifica se as ofertas enviadas nas últimas 12 horas mudaram de preço ou esgotaram.
    """
    print("\n🔍 [Verificador] Iniciando verificação de ofertas expiradas nas últimas 12 horas...")
    agora = time.time()
    limite_tempo = 12 * 3600
    
    recentes = [item for item in historico if isinstance(item, dict) and not item.get("expirado", False) and (agora - item.get("timestamp", 0)) < limite_tempo]
    
    if not recentes:
        print("🤷‍♂️ [Verificador] Nenhuma oferta recente para verificar.")
        return
        
    print(f"📊 [Verificador] {len(recentes)} ofertas recentes serão checadas.")
    
    try:
        if os.path.exists("sessao_ml.json"):
            with open("sessao_ml.json", "r", encoding="utf-8") as f:
                ml_state = json.load(f)
                ml_cookies = ml_state.get("cookies", [])
                whatsapp.context.add_cookies(ml_cookies)
                print("   [Verificador] Cookies do Mercado Livre injetados.")
                
        from amazon_scraper import ler_env_local, parse_cookies_amazon
        env_vars = ler_env_local()
        cookie_str = env_vars.get("AMAZON_COOKIES", "")
        if cookie_str:
            amz_cookies = parse_cookies_amazon(cookie_str)
            whatsapp.context.add_cookies(amz_cookies)
            print("   [Verificador] Cookies da Amazon injetados.")
    except Exception as e:
        print(f"⚠️ [Verificador] Erro ao injetar cookies para checagem: {e}")

    historico_alterado = False
    
    for item in recentes:
        link_bruto = item.get("link_bruto")
        preco_envio = item.get("preco", 0.0)
        titulo = item.get("titulo", "Produto")
        
        if not link_bruto or preco_envio <= 0:
            continue
            
        print(f"🔄 [Verificador] Checando: '{titulo[:30]}'...")
        temp_page = None
        try:
            temp_page = whatsapp.context.new_page()
            temp_page.goto(link_bruto, timeout=25000, wait_until="domcontentloaded")
            temp_page.wait_for_load_state("domcontentloaded")
            temp_page.wait_for_timeout(2000)
            
            expirou, preco_novo, motivo = checar_pagina_produto(temp_page, link_bruto, preco_envio)
            
            # Se fomos bloqueados por cookies expirados/inválidos no Mercado Livre, limpamos os cookies e tentamos novamente sem login
            if "mercadolivre.com" in link_bruto.lower() and motivo == "bloqueio_verificacao":
                print("   [Verificador] Mercado Livre exigiu verificação. Limpando cookies e tentando novamente...")
                try:
                    whatsapp.context.clear_cookies(domain="mercadolivre.com.br")
                    whatsapp.context.clear_cookies(domain=".mercadolivre.com.br")
                    whatsapp.context.clear_cookies(domain="mercadolibre.com")
                    whatsapp.context.clear_cookies(domain=".mercadolibre.com")
                except Exception as e:
                    print(f"   [Verificador] Erro ao limpar cookies do Mercado Livre: {e}")
                    
                # Fecha a página bloqueada e abre uma nova
                temp_page.close()
                temp_page = whatsapp.context.new_page()
                temp_page.goto(link_bruto, timeout=25000, wait_until="domcontentloaded")
                temp_page.wait_for_load_state("domcontentloaded")
                temp_page.wait_for_timeout(2000)
                
                expirou, preco_novo, motivo = checar_pagina_produto(temp_page, link_bruto, preco_envio)
            
            if expirou:
                print(f"🚨 [Verificador] Oferta expirada! Motivo: {motivo}")
                item["expirado"] = True
                historico_alterado = True
                
                msg_alerta = f"⚠️ *OFERTA ENCERRADA* ⚠️\n\n*Produto:* {titulo}\n\nO produto esgotou ou voltou ao preço normal."
                if preco_novo and preco_novo > preco_envio:
                    msg_alerta = f"⚠️ *PREÇO ALTERADO* ⚠️\n\n*Produto:* {titulo}\n\nO valor subiu de ~R$ {preco_envio:.2f}~ para *R$ {preco_novo:.2f}*."
                
                categoria = categorizar_produto(titulo)
                grupo_destino = GRUPO_UNICO_NOME if UNIFICAR_GRUPOS else categoria
                
                print(f"✉️ Enviando alerta de encerramento para grupo '{grupo_destino}'...")
                whatsapp.enviar_mensagem_grupo(grupo_destino, msg_alerta)
                time.sleep(2)
            else:
                if motivo == "bloqueio_verificacao":
                    print(f"   [Verificador] Não foi possível verificar o item (Bloqueio de CAPTCHA/Verificação). Mantendo ativo.")
                else:
                    print(f"   [Verificador] Oferta ativa (Preço atual: R$ {preco_novo if preco_novo else preco_envio})")
                
        except Exception as err:
            print(f"⚠️ [Verificador] Erro ao checar item {titulo[:20]}: {err}")
        finally:
            if temp_page:
                try:
                    temp_page.close()
                except:
                    pass
                    
    if historico_alterado:
        salvar_historico(historico)

def git_sync_pull():
    """Tenta puxar atualizações do histórico no GitHub antes de rodar"""
    import subprocess
    try:
        print("🔄 [Git Sync] Buscando atualizações do histórico no GitHub...")
        result = subprocess.run(
            ["git", "pull", "--autostash", "--rebase"], 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True, 
            timeout=15
        )
        if result.returncode == 0:
            print("✅ [Git Sync] Histórico atualizado com sucesso do GitHub.")
        else:
            print(f"⚠️ [Git Sync] Aviso ao atualizar do GitHub (pull): {result.stderr.strip()}")
    except Exception as e:
        print(f"⚠️ [Git Sync] Não foi possível atualizar do GitHub: {e}")

def git_sync_push():
    """Tenta commitar e enviar as atualizações do histórico e da vitrine web para o GitHub"""
    import subprocess
    try:
        arquivos_sync = [HISTORICO_FILE]
        for arq_extra in ["index.html", "vitrine_ofertas.json"]:
            if os.path.exists(arq_extra):
                arquivos_sync.append(arq_extra)

        status_res = subprocess.run(
            ["git", "status", "--porcelain"] + arquivos_sync,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=5
        )
        if status_res.stdout.strip():
            print("📤 [Git Sync] Enviando novo histórico e Vitrine Online para o GitHub...")
            subprocess.run(["git", "add"] + arquivos_sync, check=True, timeout=5)
            msg = f"Auto-update history & vitrine: {int(time.time())}"
            subprocess.run(["git", "commit", "-m", msg], check=True, timeout=5)
            push_res = subprocess.run(
                ["git", "push"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=20
            )
            if push_res.returncode == 0:
                print("✅ [Git Sync] Histórico e Vitrine Online atualizados no GitHub!")
            else:
                print(f"⚠️ [Git Sync] Falha no git push: {push_res.stderr.strip()}")
        else:
            print("🤷‍♂️ [Git Sync] Histórico de envios sem alterações para enviar.")
    except Exception as e:
        print(f"⚠️ [Git Sync] Não foi possível sincronizar o histórico com o GitHub: {e}")

def orquestrar_bot():
    # Salvaguarda: Evita enviar mensagens de madrugada (das 23h às 08h) para não incomodar os membros
    import datetime
    hora_atual = datetime.datetime.now().hour
    if hora_atual >= 23 or hora_atual < 8:
        print("💤 Shhh! Está muito tarde ou muito cedo. Evitando envios de madrugada para não incomodar os membros.")
        print("🏁 Operação cancelada devido ao horário silencioso.")
        return

    agora = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    print("🚀 =========================================")
    print("🤖 BOT DE AFILIADOS MERCADO LIVRE & WHATSAPP")
    print(f"📡 Modo de Busca Ativo: {MODO_DE_BUSCA}")
    print(f"📅 Data/Hora de Execução: {agora}")
    print("🚀 =========================================\n")
    
    git_sync_pull()
    
    headless_mode = "--headless" in sys.argv
    
    historico = carregar_historico()
    historico_ids = {h["id"] for h in historico if isinstance(h, dict)}
    historico_links = {h["link_bruto"] for h in historico if isinstance(h, dict) and h.get("link_bruto")}
    
    ofertas_encontradas = []
    seen_ids = set() # Evita duplicados capturados na mesma execução do bot
    seen_titles = set() # Evita duplicados por semelhança de título na mesma execução
    
    # 1. FASE DE SCRAPING: Busca as ofertas do Mercado Livre, Amazon, Magalu, Shopee e Promobit
    print("🔍 [1/3] Iniciando varredura de ofertas...")
    
    if MODO_DE_BUSCA == "OFERTAS_DO_DIA":
        # Promobit
        if BUSCAR_NO_PROMOBIT:
            try:
                resultados_pb = buscar_ofertas_promobit(desconto_minimo=DESCONTO_MINIMO_GERAL, limite=15)
                for item in resultados_pb:
                    if FILTRAR_OFERTAS_DO_DIA_POR_TERMOS and not atende_filtro_termos(item["titulo"]):
                        continue
                    adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico)
            except Exception as pb_err:
                print(f"⚠️ Erro ao buscar no Promobit: {pb_err}")

        # Mercado Livre
        if BUSCAR_NO_MERCADO_LIVRE:
            try:
                resultados = buscar_ofertas_do_dia(desconto_minimo=DESCONTO_MINIMO_GERAL, limite=30, headless=headless_mode)
                for item in resultados:
                    if FILTRAR_OFERTAS_DO_DIA_POR_TERMOS and not atende_filtro_termos(item["titulo"]):
                        continue
                    adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico)
            except Exception as ml_err:
                print(f"⚠️ Erro ao buscar no Mercado Livre: {ml_err}")
                    
        # Amazon
        if BUSCAR_NA_AMAZON:
            try:
                resultados_amz = buscar_ofertas_do_dia_amazon(desconto_minimo=DESCONTO_MINIMO_GERAL, limite=15)
                for item in resultados_amz:
                    if FILTRAR_OFERTAS_DO_DIA_POR_TERMOS and not atende_filtro_termos(item["titulo"]):
                        continue
                    adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico)
            except Exception as amz_err:
                print(f"⚠️ Erro ao buscar na Amazon: {amz_err}")

        # Magazine Luiza
        if BUSCAR_NA_MAGALU:
            try:
                resultados_mgl = buscar_ofertas_do_dia_magalu(desconto_minimo=DESCONTO_MINIMO_GERAL, limite=15)
                for item in resultados_mgl:
                    if FILTRAR_OFERTAS_DO_DIA_POR_TERMOS and not atende_filtro_termos(item["titulo"]):
                        continue
                    adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico)
            except Exception as mgl_err:
                print(f"⚠️ Erro ao buscar na Magalu: {mgl_err}")

        # Shopee
        if BUSCAR_NA_SHOPEE:
            try:
                resultados_shp = buscar_ofertas_do_dia_shopee(desconto_minimo=DESCONTO_MINIMO_GERAL, limite=15)
                for item in resultados_shp:
                    if FILTRAR_OFERTAS_DO_DIA_POR_TERMOS and not atende_filtro_termos(item["titulo"]):
                        continue
                    adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico)
            except Exception as shp_err:
                print(f"⚠️ Erro ao buscar na Shopee: {shp_err}")
    else:
        # Garimpa termo por termo nas lojas ativas
        for busca in TERMOS_BUSCA:
            termo = busca["termo"]
            desc_min = busca["desconto_minimo"]
            
            # Mercado Livre
            if BUSCAR_NO_MERCADO_LIVRE:
                try:
                    ml_res = buscar_promocoes(termo, desconto_minimo=desc_min, limite=1, headless=headless_mode)
                    for item in ml_res:
                        adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico)
                except Exception as ml_err:
                    print(f"⚠️ Erro ao buscar '{termo}' no Mercado Livre: {ml_err}")
                        
            # Amazon
            if BUSCAR_NA_AMAZON:
                try:
                    amz_res = buscar_promocoes_amazon(termo, desconto_minimo=desc_min, limite=1)
                    for item in amz_res:
                        adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico)
                except Exception as amz_err:
                    print(f"⚠️ Erro ao buscar '{termo}' na Amazon: {amz_err}")

            # Magazine Luiza
            if BUSCAR_NA_MAGALU:
                try:
                    mgl_res = buscar_promocoes_magalu(termo, desconto_minimo=desc_min, limite=1)
                    for item in mgl_res:
                        adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico)
                except Exception as mgl_err:
                    print(f"⚠️ Erro ao buscar '{termo}' na Magalu: {mgl_err}")

            # Shopee
            if BUSCAR_NA_SHOPEE:
                try:
                    shp_res = buscar_promocoes_shopee(termo, desconto_minimo=desc_min, limite=1)
                    for item in shp_res:
                        adicionar_oferta_se_valida(item, ofertas_encontradas, seen_ids, seen_titles, historico_ids, historico_links, historico)
                except Exception as shp_err:
                    print(f"⚠️ Erro ao buscar '{termo}' na Shopee: {shp_err}")
                        
            time.sleep(1.5)
            
    # Filtra e ordena as ofertas encontradas pelo maior desconto
    ofertas_encontradas = sorted(ofertas_encontradas, key=lambda x: x['desconto'], reverse=True)
    
    print(f"\n📊 Encontradas {len(ofertas_encontradas)} candidatas novas para validação e envio (limite: {LIMITE_MENSAGENS_POR_RODADA})!")
    if not ofertas_encontradas and MODO_DE_BUSCA != "OFERTAS_DO_DIA": # No ofertas_do_dia, rodamos o verificador mesmo se sem novas ofertas
        print("🤷‍♂️ Nenhuma oferta nova para enviar nesta rodada.")
        return
        
    # 2. FASE DE CONVERSÃO E VALIDAÇÃO: Converte e valida cada link até atingir o limite da rodada
    print("\n🔗 [2/3] Iniciando conversão e validação de links de afiliado...")
    ofertas_prontas = []
    
    for item in ofertas_encontradas:
        if len(ofertas_prontas) >= LIMITE_MENSAGENS_POR_RODADA:
            break
        print(f"🔄 Convertendo link para: {item['titulo'][:40]}...")
        ja_eh_nosso_shopee = (item.get("loja") == "Shopee")
        link_afiliado = gerar_link_bot(item["link_bruto"], ja_eh_nosso_afiliado=ja_eh_nosso_shopee)
        
        if not link_afiliado:
            print(f"❌ Não foi possível gerar link de afiliado para '{item['titulo'][:30]}'")
            continue

        link_valido, motivo_validacao = validar_link_final_oferta(link_afiliado)
        if not link_valido:
            print(f"🚫 [Validação de Link] Oferta descartada ({motivo_validacao}): '{item['titulo'][:35]}' -> {link_afiliado[:80]}")
            continue

        item["link_afiliado"] = link_afiliado
        ofertas_prontas.append(item)
        
    print(f"\n✅ {len(ofertas_prontas)} links convertidos e validados com sucesso!")

    # 3. FASE DE ENVIO WHATSAPP: Abre o WhatsApp e envia as mensagens
    print("\n📱 [3/3] Iniciando conexão com o WhatsApp Web para envio...")
    whatsapp = WhatsAppSender()
    
    # Inicia o WhatsApp (usa o headless_mode detectado)
    if whatsapp.iniciar(headless=headless_mode):
        # Executa verificação e envio de alertas de ofertas expiradas antes de novos envios
        # checar_e_alertar_expirados(whatsapp, historico)

        
        for idx, item in enumerate(ofertas_prontas):
            item_id = obter_id_unico(item)
            
            # Verifica se é menor preço histórico
            menor_preco = False
            preco_min_hist = encontrar_preco_minimo_historico(item_id, item["titulo"], historico)
            if preco_min_hist != float('inf') and item["preco_atual"] < preco_min_hist:
                menor_preco = True
                
            mensagem = formatar_mensagem_oferta(
                titulo=item["titulo"],
                preco_original=item["preco_original"],
                preco_atual=item["preco_atual"],
                desconto=item["desconto"],
                link_afiliado=item["link_afiliado"],
                cupom=item.get("cupom"),
                menor_preco=menor_preco,
                vendas=item.get("vendas", 0)
            )
            
            # Faz o download da imagem do produto se existir
            caminho_imagem = None
            url_img = item.get("link_imagem")
            if url_img:
                caminho_imagem = f"temp_{idx}_{int(time.time())}.jpg"
                print(f"📥 Baixando imagem do produto para envio...")
                baixado = baixar_imagem(url_img, caminho_imagem)
                if not baixado:
                    caminho_imagem = None
            
            # Define se envia para o grupo unificado ou para o grupo de categoria
            grupo_destino = GRUPO_UNICO_NOME if UNIFICAR_GRUPOS else item["categoria"]
            
            # Envia para o grupo de destino com a imagem correspondente
            sucesso = whatsapp.enviar_mensagem_grupo(grupo_destino, mensagem, caminho_imagem)
            
            # Limpa o arquivo de imagem temporário após o envio
            if caminho_imagem and os.path.exists(caminho_imagem):
                try:
                    os.remove(caminho_imagem)
                except Exception as ex:
                    print(f"⚠️ Erro ao remover imagem temporária: {ex}")
            
            if sucesso:
                item["id"] = item_id
                # Adiciona ao histórico o objeto detalhado
                historico.append({
                    "id": item_id,
                    "link_bruto": item["link_bruto"],
                    "link_afiliado": item["link_afiliado"],
                    "link_imagem": item.get("link_imagem", ""),
                    "titulo": item["titulo"],
                    "preco": float(item["preco_atual"]),
                    "preco_original": float(item.get("preco_original", item["preco_atual"])),
                    "desconto": item.get("desconto", 0),
                    "cupom": item.get("cupom"),
                    "vendas": item.get("vendas", 0),
                    "timestamp": time.time(),
                    "expirado": False
                })
                salvar_historico(historico)
            
            # Adiciona delay humanizado anti-banimento se ainda houver mais mensagens a enviar
            if idx < len(ofertas_prontas) - 1:
                delay_tempo = random.randint(10, 25)
                print(f"⏳ Aguardando {delay_tempo} segundos (delay anti-ban) antes do próximo envio...")
                time.sleep(delay_tempo)
            
        whatsapp.fechar()
    else:
        print("🚨 Falha ao conectar no WhatsApp Web. Verifique a sessão.")

    # Atualiza a Vitrine Online (index.html) com as ofertas desta rodada e o histórico
    try:
        atualizar_vitrine_html(novas_ofertas=ofertas_prontas, historico=historico)
    except Exception as vit_err:
        print(f"⚠️ [Vitrine] Erro ao atualizar vitrine online: {vit_err}")

    git_sync_push()
    print("\n🏁 Operação concluída com sucesso!")

if __name__ == "__main__":
    orquestrar_bot()