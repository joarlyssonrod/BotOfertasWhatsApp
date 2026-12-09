import os
import re
import json
import urllib.parse
import sys
from shopee_api import converter_link_shopee, ler_env_local
from aliexpress_api import gerar_link_afiliado_aliexpress

# Configura o stdout para UTF-8 no Windows
sys.stdout.reconfigure(encoding='utf-8')

def obter_store_name():
    """Retorna o nome da loja Magazine Voce do usuario sem depender do Playwright"""
    env = ler_env_local()
    return env.get("MAGALU_STORE_NAME", "magazinejoarlysson")

def _converter_link_ml_api(url_limpa, affiliate_id="joarlyssonrodrigues"):
    """
    Tenta converter o link do Mercado Livre via API interna do Stripe/Linkbuilder
    usando os cookies do .env ou sessao_ml.json para gerar o short_url (/sec/...) oficial.
    """
    try:
        from curl_cffi import requests as cffi_requests
    except ImportError:
        import requests as cffi_requests

    env = ler_env_local()
    cookie_str = env.get("MERCADO_LIVRE_COOKIES", "")

    # Se não tiver no .env, monta a partir do sessao_ml.json
    if not cookie_str and os.path.exists("sessao_ml.json"):
        try:
            with open("sessao_ml.json", "r", encoding="utf-8") as f:
                ml_data = json.load(f)
                cookies_list = ml_data.get("cookies", [])
                cookie_pairs = [f"{c['name']}={c['value']}" for c in cookies_list if "mercadoli" in c.get("domain", "")]
                cookie_str = "; ".join(cookie_pairs)
        except Exception:
            pass

    if not cookie_str:
        return None

    # Extrai _csrf se disponível nos cookies
    csrf_match = re.search(r'_csrf=([^;\s]+)', cookie_str)
    csrf_token = csrf_match.group(1) if csrf_match else ""

    endpoint = "https://www.mercadolivre.com.br/affiliate-program/api/v2/stripe/user/links"
    headers = {
        "accept": "application/json, text/plain, */*",
        "content-type": "application/json",
        "cookie": cookie_str,
        "origin": "https://produto.mercadolivre.com.br",
        "referer": url_limpa,
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    }
    if csrf_token:
        headers["x-csrf-token"] = csrf_token

    payload = {
        "url": url_limpa,
        "tag": affiliate_id
    }

    try:
        if hasattr(cffi_requests, "Session") and "curl_cffi" in cffi_requests.__name__:
            resp = cffi_requests.post(endpoint, headers=headers, json=payload, impersonate="chrome110", timeout=10, verify=False)
        else:
            resp = cffi_requests.post(endpoint, headers=headers, json=payload, timeout=10, verify=False)

        if resp.status_code == 200:
            dados = resp.json()
            short_url = dados.get("short_url") or dados.get("url")
            if short_url:
                print(f"✅ Link Mercado Livre oficial (/sec/) gerado com sucesso: {short_url}")
                return short_url
    except Exception as e:
        print(f"⚠️ [ML Afiliado] Aviso ao tentar API Linkbuilder: {e}")

    return None

def _resolver_redirecionamento(url, timeout=10):
    """Segue redirecionamentos HTTP para descobrir a URL final de produto."""
    try:
        from curl_cffi import requests as req_lib
        resp = req_lib.get(url, impersonate="chrome", allow_redirects=True, timeout=timeout, verify=False)
        return resp.url or url
    except Exception:
        try:
            import requests as req_lib
            resp = req_lib.get(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"},
                allow_redirects=True,
                timeout=timeout,
                verify=False,
            )
            return resp.url or url
        except Exception:
            return url

def validar_link_final_oferta(link_afiliado):
    """
    Valida estruturalmente (e via HTTP quando aplicável) que o link final de afiliado
    é uma URL válida de produto/afiliado e não uma página 404, login, busca ou link quebrado.
    """
    if not link_afiliado or not isinstance(link_afiliado, str):
        return False, "link vazio"

    url = link_afiliado.strip()
    if any(ch.isspace() for ch in url):
        return False, "link contém espaços/quebras de linha"

    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return False, "esquema ou domínio inválido"

    host = parsed.netloc.lower()
    path = parsed.path or ""
    url_lower = url.lower()

    # Bloqueia domínios quebrados ou páginas claramente inválidas
    if "m.www." in host or "promobit.com.br" in host:
        return False, f"domínio inválido ({host})"

    padroes_invalidos = (
        "/social/", "/login", "/signin", "/captcha", "/verify/",
        "account-verification", "/errors/", "/404", "/not-found",
        "/busca/", "/search?", "/cart", "/checkout"
    )
    if any(p in url_lower for p in padroes_invalidos):
        return False, "link aponta para página inválida (login/captcha/busca/social)"

    # Validação estrutural específica por loja
    if "amazon.com.br" in host:
        if not re.search(r'/dp/[A-Z0-9]{10}\b', path, re.IGNORECASE):
            return False, "link Amazon sem ASIN válido (/dp/)"
        if "tag=" not in parsed.query.lower():
            return False, "link Amazon sem tag de afiliado"

    elif "magazinevoce.com.br" in host:
        store_name = obter_store_name().lower()
        if f"/{store_name}/" not in path.lower() or not re.search(r'/p/[a-zA-Z0-9]+', path):
            return False, "link Magalu sem loja/produto válido (/p/)"
        # Validação HTTP ao vivo (Magalu retorna 404 confiável via curl_cffi quando o produto não existe na loja)
        try:
            from curl_cffi import requests as cffi_requests
            resp = cffi_requests.get(url, impersonate="chrome", allow_redirects=True, timeout=10, verify=False)
            if resp.status_code in (404, 410):
                return False, f"link Magalu retornou HTTP {resp.status_code}"
            final_path = urllib.parse.urlparse(resp.url).path.lower()
            if "/p/" not in final_path:
                return False, f"link Magalu redirecionou fora da página de produto ({resp.url[:70]})"
        except Exception as e:
            print(f"⚠️ [Validador] Aviso ao checar HTTP Magalu (mantendo oferta válida): {e}")

    elif "mercadolivre.com" in host or "mercadolibre.com" in host:
        eh_sec = "/sec/" in path.lower()
        eh_prod = bool(re.search(r'(MLB[U]?[-]?\d+)', url, re.IGNORECASE))
        if not (eh_sec or eh_prod):
            return False, "link Mercado Livre sem ID de produto ou /sec/"

    elif "shopee.com.br" in host:
        eh_curto = host == "s.shopee.com.br" and len(path.strip("/")) >= 5
        if not eh_curto:
            return False, "link Shopee não é shortLink de afiliado (s.shopee.com.br)"

    elif "aliexpress.com" in host:
        eh_curto = "s.click.aliexpress.com" in host
        eh_item = bool(re.search(r'/item/\d+\.html', path, re.IGNORECASE))
        if not (eh_curto or eh_item):
            return False, "link AliExpress inválido"

    else:
        return False, f"domínio não suportado ({host})"

    return True, "ok"

def gerar_link_bot(url_produto, pagina_ativa=None, ja_eh_nosso_afiliado=False):
    """
    Gera instantaneamente o link de afiliado para Shopee, Amazon, Mercado Livre, Magalu ou AliExpress.
    Retorna None para URLs quebradas, genéricas ou de lojas não afiliadas.
    """
    if not url_produto or not isinstance(url_produto, str):
        return None

    url_limpa = url_produto.strip()
    env = ler_env_local()
    url_lower = url_limpa.lower()

    # Resolve encurtadores conhecidos antes de identificar a loja
    if any(dom in url_lower for dom in ("amzn.to/", "a.co/", "magalu.com/", "divulgador.magalu.com/", "mercadolivre.com/sec/")):
        url_limpa = _resolver_redirecionamento(url_limpa)
        url_lower = url_limpa.lower()

    # 1. MERCADO LIVRE
    if "mercadolivre.com" in url_lower or "mercadolibre.com" in url_lower:
        # Bloqueia páginas não-produto (perfis sociais, listagens, ofertas genéricas, login/verificação)
        bloqueados_ml = ("/social/", "/gz/account-verification", "/login", "/captcha", "lista.mercadolivre", "myaccount.", "/ofertas")
        if any(b in url_lower for b in bloqueados_ml):
            print(f"🚫 [ML Afiliado] Ignorando URL não-produto do Mercado Livre: {url_limpa[:80]}")
            return None

        # Remove parâmetros de afiliados de terceiros (como Promobit matt_tool_id=76706625)
        url_sem_query = url_limpa.split("?")[0].split("#")[0]
        if not re.search(r'(MLB[U]?[-]?\d+)', url_sem_query, re.IGNORECASE):
            print(f"🚫 [ML Afiliado] URL do Mercado Livre sem ID de produto (MLB/MLBU): {url_sem_query[:80]}")
            return None

        affiliate_id = env.get("ML_AFFILIATE_ID", "joarlyssonrodrigues")

        # Tenta gerar o link curto oficial /sec/ via API do Linkbuilder
        link_sec = _converter_link_ml_api(url_sem_query, affiliate_id)
        if link_sec and link_sec.startswith("http"):
            return link_sec

        # Fallback com parâmetros de campanha limpa
        link_afiliado = f"{url_sem_query}?matt_word={affiliate_id}&affiliate={affiliate_id}"
        print(f"✅ Link Mercado Livre convertido (fallback): {link_afiliado}")
        return link_afiliado

    # 2. AMAZON
    elif "amazon.com" in url_lower:
        decoded_link = urllib.parse.unquote(url_limpa)
        asin_match = re.search(r'/(?:dp|gp/product|gp/aw/d|exec/obidos/ASIN)/([A-Z0-9]{10})\b', decoded_link, re.IGNORECASE)
        affiliate_tag = env.get("AMAZON_AFFILIATE_TAG", "jrodrigues07-20")

        if not asin_match:
            print(f"🚫 [Amazon Afiliado] URL da Amazon sem ASIN de produto válido (página genérica/busca): {url_limpa[:80]}")
            return None

        asin = asin_match.group(1).upper()
        link_afiliado = f"https://www.amazon.com.br/dp/{asin}?tag={affiliate_tag}"
        print(f"✅ Link Amazon convertido instantaneamente: {link_afiliado}")
        return link_afiliado

    # 3. MAGAZINE LUIZA
    elif "magazineluiza.com.br" in url_lower or "magazinevoce.com.br" in url_lower:
        store_name = obter_store_name()
        parsed = urllib.parse.urlparse(url_limpa)
        path = parsed.path or ""

        # Corrige links intermediários do Promobit (/divulgador/oferta/ -> /p/)
        path = path.replace("/divulgador/oferta/", "/p/")

        # Remove prefixo de loja antigo caso venha de magazinevoce.com.br/<outra_loja>/...
        if "magazinevoce.com.br" in parsed.netloc.lower():
            path = re.sub(r'^/[a-zA-Z0-9_-]+(?=/|$)', '', path)

        # Garante que é realmente uma página de produto (/p/<codigo>)
        if not re.search(r'/p/[a-zA-Z0-9]+', path):
            print(f"🚫 [Magalu Afiliado] URL da Magalu não é página de produto (/p/): {url_limpa[:80]}")
            return None

        if not path.startswith("/"):
            path = "/" + path

        url_convertida = f"https://www.magazinevoce.com.br/{store_name}{path}"
        print(f"✅ Link Magalu convertido: {url_convertida}")
        return url_convertida

    # 4. SHOPEE
    elif "shopee.com" in url_lower or "shp.ee" in url_lower:
        return converter_link_shopee(url_limpa, ja_eh_nosso_afiliado=ja_eh_nosso_afiliado)

    # 5. ALIEXPRESS
    elif "aliexpress.com" in url_lower:
        return gerar_link_afiliado_aliexpress(url_limpa)

    # Lojas não afiliadas retornam None para serem descartadas automaticamente pelo bot
    print(f"🚫 [Filtro Afiliados] Ignorando oferta de loja não afiliada: {url_limpa[:60]}...")
    return None

if __name__ == "__main__":
    # Testes rápidos de conversão
    ml_url = "https://produto.mercadolivre.com.br/MLB-5298350806-capa-chuva-motoqueiro-pvc-impermeavel-motoboy-emborrachada-_JM#position=1&tracking_id=123"
    amazon_url = "https://www.amazon.com.br/Kindle-11a-Gera%C3%A7%C3%A3o-Fic%C3%A7%C3%A3o-Preto/dp/B09T2CXSGT55/ref=sr_1_1?qid=123"
    magalu_url = "https://www.magazineluiza.com.br/smartphone-samsung-galaxy-a15-4g-128gb-preto-azul-4gb-ram-65-cam-tripla-50mp-selfie-13mp/p/238127900/te/ga15/"
    ig_url = "https://www.instant-gaming.com/pt/14842-comprar-ea-sports-fc-25-pc-jogo-ea-app/"
    shopee_url = "https://shopee.com.br/product/123/456"
    
    print("🧪 Testando conversões rápidas:")
    gerar_link_bot(ml_url)
    gerar_link_bot(amazon_url)
    gerar_link_bot(magalu_url)
    gerar_link_bot(ig_url)
    gerar_link_bot(shopee_url)