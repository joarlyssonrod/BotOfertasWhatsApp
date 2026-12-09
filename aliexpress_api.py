import os
import sys
import re
import time
import hashlib
import hmac
import requests
import urllib3

# Suprime avisos de certificado SSL autoassinado/inseguro em redes corporativas
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Habilita UTF8 para os prints no Windows
sys.stdout.reconfigure(encoding='utf-8')

# Endpoint oficial da API do AliExpress (Sync Gateway - suporta aliexpress.affiliate.link.generate)
URL_ALIEXPRESS_SYNC = "https://api-sg.aliexpress.com/sync"

def ler_env_local():
    """Le o arquivo .env local de forma robusta e sem dependencias externas"""
    env_data = {}
    if os.path.exists(".env"):
        try:
            with open(".env", "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, value = line.split("=", 1)
                        value = value.strip('"').strip("'")
                        env_data[key.strip()] = value.strip()
        except Exception as e:
            print(f"⚠️ Erro ao ler .env: {e}")
    return env_data

def calcular_assinatura_sha256(params, app_secret):
    """Calcula a assinatura HMAC-SHA256 exigida pelo endpoint /sync do AliExpress"""
    sorted_keys = sorted(params.keys())
    concat = "".join(f"{k}{params[k]}" for k in sorted_keys)
    return hmac.new(app_secret.encode("utf-8"), concat.encode("utf-8"), hashlib.sha256).hexdigest().upper()

def normalizar_url_aliexpress(link_bruto):
    """
    Resolve links curtos (s.click / a.aliexpress) se necessário e extrai a URL canônica
    de produto https://www.aliexpress.com/item/<ID>.html. Retorna None se não for produto.
    """
    url = (link_bruto or "").strip()
    if not url:
        return None

    # Se for link curto/redirecionador, resolve o destino real primeiro
    if any(dom in url.lower() for dom in ("a.aliexpress.com", "s.click.aliexpress.com")):
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"},
                allow_redirects=True,
                timeout=10,
                verify=False,
            )
            if resp.url:
                url = resp.url
        except Exception as e:
            print(f"⚠️ [AliExpress API] Falha ao resolver link curto ({url[:50]}): {e}")

    item_match = re.search(r'/(?:item|i)/(\d+)\.html', url, re.IGNORECASE)
    if not item_match:
        print(f"🚫 [AliExpress API] URL não corresponde a uma página de produto válida: {url[:80]}")
        return None

    return f"https://www.aliexpress.com/item/{item_match.group(1)}.html"

def gerar_link_afiliado_aliexpress(link_bruto):
    """
    Converte uma URL bruta do AliExpress em um link de afiliado usando a API oficial (/sync + HMAC-SHA256).
    """
    env = ler_env_local()
    app_key = env.get("ALIEXPRESS_APP_KEY")
    app_secret = env.get("ALIEXPRESS_APP_SECRET")
    tracking_id = env.get("ALIEXPRESS_TRACKING_ID", "default")

    if not app_key or not app_secret:
        print("⚠️ [AliExpress API] Chaves ALIEXPRESS_APP_KEY ou ALIEXPRESS_APP_SECRET não configuradas no .env")
        return None

    link_limpo = normalizar_url_aliexpress(link_bruto)
    if not link_limpo:
        return None

    # Timestamp em milissegundos UTC (formato oficial do gateway /sync, imune a fuso horário)
    timestamp_ms = str(int(time.time() * 1000))

    params = {
        "app_key": app_key,
        "method": "aliexpress.affiliate.link.generate",
        "timestamp": timestamp_ms,
        "sign_method": "sha256",
        "promotion_link_type": "0",
        "source_values": link_limpo,
        "tracking_id": tracking_id,
    }

    params["sign"] = calcular_assinatura_sha256(params, app_secret)

    try:
        response = requests.post(URL_ALIEXPRESS_SYNC, data=params, timeout=15, verify=False)
        if response.status_code == 200:
            dados = response.json()
            error_response = dados.get("error_response")
            if error_response:
                print(f"❌ [AliExpress API] Erro retornado pela API: {error_response.get('sub_msg') or error_response.get('msg')}")
                return None

            resp_generate = dados.get("aliexpress_affiliate_link_generate_response")
            if resp_generate:
                resp_result = resp_generate.get("resp_result", {})
                code = resp_result.get("resp_code")
                if code == 200 or str(code) == "200":
                    links = resp_result.get("result", {}).get("promotion_links", {}).get("promotion_link", [])
                    if links and isinstance(links, list):
                        primeiro = links[0]
                        link_afiliado = primeiro.get("promotion_link")
                        if link_afiliado and isinstance(link_afiliado, str) and link_afiliado.startswith("http"):
                            print(f"✅ [AliExpress API] Link convertido com sucesso: {link_afiliado}")
                            return link_afiliado
                        motivo = primeiro.get("message") or "item não elegível para afiliado"
                        print(f"🚫 [AliExpress API] Item sem link de afiliado: {motivo}")
                        return None
                    print("❌ [AliExpress API] Nenhum promotion_link retornado pela API.")
                else:
                    print(f"❌ [AliExpress API] Código de erro na resposta: {code} - {resp_result.get('resp_msg')}")
            else:
                print(f"❌ [AliExpress API] Resposta em formato inesperado: {dados}")
        else:
            print(f"❌ [AliExpress API] Erro HTTP {response.status_code}: {response.text[:300]}")
    except Exception as e:
        print(f"❌ [AliExpress API] Erro de rede ou parse: {e}")

    return None

if __name__ == "__main__":
    print("🧪 Testando conversão de link AliExpress:")
    test_url = "https://www.aliexpress.com/item/1005006208649931.html"
    link = gerar_link_afiliado_aliexpress(test_url)
    print(f"Resultado: {link}")
