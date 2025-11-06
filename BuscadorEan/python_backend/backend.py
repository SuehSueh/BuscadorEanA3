#!/usr/bin/env python3
# backend.py - Versão com suporte a filtros de fontes (--sources) e logs melhorados

import argparse
import time
import random
import pandas as pd
import re
import json
import sys
import traceback

# selenium / undetected_chromedriver
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def emit(event_type, **data):
    """Envia um JSON para stdout (o main do Electron lê isso)."""
    payload = {"type": event_type}
    payload.update(data)
    print(json.dumps(payload, ensure_ascii=False), flush=True)


# ======================
# Funções de busca
# ======================

def buscar_barcodelookup(driver, ean):
    try:
        url = f"https://www.barcodelookup.com/{ean}"
        driver.get(url)
        descricao = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.product-details h4"))
        ).text.strip()
        return descricao, "BarcodeLookup", url
    except Exception as e:
        emit("log", message=f"[BarcodeLookup] erro para {ean}: {str(e)}")
        return "Não encontrado", "BarcodeLookup", ""


def buscar_cosmos(driver, ean):
    url = f"https://cosmos.bluesoft.com.br/produtos/{ean}"
    driver.get(url)
    try:
        # descrição principal
        descricao = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "product_description"))
        ).text.strip()

        resultado = descricao

        # buscar tabela de unidades comerciais
        try:
            linhas = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
            for linha in linhas:
                colunas = linha.find_elements(By.TAG_NAME, "td")
                if len(colunas) >= 3:
                    gtin = colunas[0].text.strip()
                    tipo = colunas[1].text.strip()
                    embalagem = colunas[2].text.strip()

                    # normaliza GTIN e compara
                    gtin_digits = re.sub(r'\D', '', gtin)
                    ean_digits = re.sub(r'\D', '', str(ean))

                    if gtin_digits == ean_digits:
                        # se embalagem for > 1 → consideramos caixa
                        if embalagem.isdigit() and int(embalagem) > 1:
                            resultado = f"{descricao} | Caixa com {embalagem} unidades"
                        break
        except Exception:
            pass

        return resultado, "Cosmos", url   

    except Exception:
        return "Não encontrado", "Cosmos", url   

def buscar_amazon(driver, ean):
    try:
        url_busca = f"https://www.amazon.com.br/s?k={ean}"
        driver.get(url_busca)
        primeiro_produto = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.s-main-slot a.a-link-normal"))
        )
        link = primeiro_produto.get_attribute("href")
        driver.get(link)
        descricao = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "span#productTitle"))
        ).text.strip()
        return descricao, "Amazon", link
    except Exception as e:
        emit("log", message=f"[Amazon] erro para {ean}: {str(e)}")
        return "Não encontrado", "Amazon", ""


def buscar_belezanaweb(driver, ean):
    try:
        url_busca = f"https://www.belezanaweb.com.br/busca?q={ean}"
        driver.get(url_busca)
        descricao = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "h1.nproduct-title"))
        ).text.strip()
        return descricao, "BelezaNaWeb", driver.current_url
    except Exception as e:
        emit("log", message=f"[BelezaNaWeb] erro para {ean}: {str(e)}")
        return "Não encontrado", "BelezaNaWeb", ""


def buscar_epocacosmeticos(driver, ean):
    try:
        url_busca = f"https://www.epocacosmeticos.com.br/pesquisa?q={ean}"
        driver.get(url_busca)

        try:
            btn_cookie = WebDriverWait(driver, 2).until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[contains(translate(., 'ACEITAR', 'aceitar'), 'aceitar') or contains(., 'Aceitar')]")
                )
            )
            driver.execute_script("arguments[0].click();", btn_cookie)
        except:
            pass

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div[class*='product-item']"))
        )
        cards = driver.find_elements(By.CSS_SELECTOR, "div[class*='product-item']")
        if not cards:
            emit("log", message=f"[Epoca] nenhum produto encontrado para {ean}")
            return "Não encontrado", "EpocaCosmeticos", ""

        link = cards[0].find_element(By.CSS_SELECTOR, "a").get_attribute("href")
        driver.get(link)

        descricao = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "h1"))
        ).text.strip()
        return descricao, "EpocaCosmeticos", link
    except Exception as e:
        emit("log", message=f"[EpocaCosmeticos] erro para {ean}: {str(e)}")
        return "Não encontrado", "EpocaCosmeticos", ""


def buscar_shoppingdoscosmeticos(driver, ean):
    try:
        # 1️⃣ Abre a página de busca pelo EAN
        url_busca = f"https://www.shoppingdoscosmeticos.com.br/{ean}?_q={ean}&map=ft"
        driver.get(url_busca)

        # 2️⃣ Espera e clica no primeiro produto da lista
        primeiro_produto = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "div.vtex-product-summary-2-x-nameContainer h3")
            )
        )
        primeiro_produto.click()

        # 3️⃣ Espera a página do produto carregar e pega a descrição correta
        descricao = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "span.vtex-store-components-3-x-productBrand")
            )
        ).text.strip()

        return descricao, "ShoppingDosCosmeticos", driver.current_url

    except Exception as e:
        emit("log", message=f"[ShoppingDosCosmeticos] erro para {ean}: {str(e)}")
        return "Não encontrado", "ShoppingDosCosmeticos", ""


def buscar_americanas(driver, ean):
    try:
        url_busca = f"https://www.americanas.com.br/busca/{ean}"
        driver.get(url_busca)

        # Espera popup de CEP desaparecer
        try:
            WebDriverWait(driver, 6).until_not(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div[aria-label*='Digite um CEP']"))
            )
            emit("log", message=f"[Americanas] Popup de CEP aguardado para EAN {ean}.")
        except:
            emit("log", message=f"[Americanas] Popup de CEP não detectado ou timeout para EAN {ean}.")

        # Espera primeiro card de produto
        try:
            produto = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "div[data-fs-custom-product-card] a"))
            )
            href = produto.get_attribute("href")
        except Exception as e:
            emit("log", message=f"[Americanas] Nenhum produto encontrado para {ean}: {e}")
            return "Não encontrado", "Americanas", ""

        # Clica no produto
        try:
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", produto)
            time.sleep(0.5)
            produto.click()
            emit("log", message=f"[Americanas] Produto clicado - EAN {ean}.")
        except Exception as e_click:
            emit("log", message=f"[Americanas] Click falhou, abrindo link diretamente: {e_click}")
            driver.get(href)

        # Aguarda título (descrição) na página do produto
        try:
            descricao = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "h1[class^='ProductInfoCenter_title']"))
            ).text.strip()
        except Exception as e_desc:
            try:
                # Fallback: pega o primeiro <h1>
                descricao = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.TAG_NAME, "h1"))
                ).text.strip()
            except:
                emit("log", message=f"[Americanas] Não foi possível capturar descrição: {e_desc}")
                descricao = "Não encontrado"

        return descricao, "Americanas", href

    except Exception as e:
        emit("log", message=f"[Americanas] erro para {ean}: {str(e)}")
        return "Não encontrado", "Americanas", ""


# ======================
# Função principal
# ======================

def main():
    parser = argparse.ArgumentParser(description="Backend EAN Finder")
    parser.add_argument("input", nargs="?", help="Arquivo de entrada (.xlsx)")
    parser.add_argument("output", nargs="?", help="Arquivo de saída (.xlsx)")
    parser.add_argument("--input", dest="input_arg", help="Arquivo de entrada (.xlsx)")
    parser.add_argument("--output", dest="output_arg", help="Arquivo de saída (.xlsx)")
    parser.add_argument("--sources", help="Lista separada por vírgula das fontes a consultar (ex: barcodelookup,cosmos,amazon)")
    parser.add_argument("--headless", action="store_true", help="Executar Chrome em modo headless (opcional)")
    args = parser.parse_args()

    input_path = args.input_arg or args.input
    output_path = args.output_arg or args.output
    sources = args.sources.split(",") if args.sources else []

    if not input_path or not output_path:
        emit("log", message="Erro: faltam argumentos de entrada/saída")
        emit("done", output="", count=0)
        sys.exit(2)

    try:
        emit("log", message=f"INPUT: {input_path}")
        emit("log", message=f"OUTPUT: {output_path}")
        try:
            df = pd.read_excel(input_path)
        except Exception as e:
            emit("log", message=f"Falha ao ler planilha: {e}")
            emit("done", output=output_path, count=0)
            sys.exit(3)

        eans = df.iloc[:, 0].dropna().astype(str).tolist()
        total = len(eans)
        emit("started", total=total)

        if total == 0:
            emit("log", message="Nenhum EAN encontrado na planilha.")
            emit("done", output=output_path, count=0)
            return

        options = uc.ChromeOptions()
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--ignore-certificate-errors")
        if args.headless:
            options.add_argument("--headless=new")
            options.add_argument("--disable-gpu")

        emit("log", message="Inicializando driver Chrome...")
        driver = uc.Chrome(options=options)
        emit("log", message="Driver inicializado com sucesso.")

        resultados = []
        try:
            for idx, ean in enumerate(eans, start=1):
                emit("progress", current=idx, total=total, ean=ean)
                row = [ean]

                if "barcodelookup" in sources:
                    row.extend(buscar_barcodelookup(driver, ean))
                if "cosmos" in sources:
                    row.extend(buscar_cosmos(driver, ean))
                if "amazon" in sources:
                    row.extend(buscar_amazon(driver, ean))
                if "belezanaweb" in sources:
                    row.extend(buscar_belezanaweb(driver, ean))
                if "epoca" in sources:
                    row.extend(buscar_epocacosmeticos(driver, ean))
                if "shopping" in sources:
                    row.extend(buscar_shoppingdoscosmeticos(driver, ean))
                if "americanas" in sources:
                    row.extend(buscar_americanas(driver, ean))

                resultados.append(row)
                time.sleep(random.uniform(1.0, 2.0))
        finally:
            try:
                driver.quit()
                emit("log", message="Driver finalizado.")
            except Exception:
                pass

        emit("log", message="Salvando arquivo de saída...")
        colunas = ["EAN"]

        if "barcodelookup" in sources:
            colunas += ["Descrição1", "Fonte1", "Link1"]
        if "cosmos" in sources:
            colunas += ["Descrição2", "Fonte2", "Link2"]
        if "amazon" in sources:
            colunas += ["Descrição3", "Fonte3", "Link3"]
        if "belezanaweb" in sources:
            colunas += ["Descrição4", "Fonte4", "Link4"]
        if "epoca" in sources:
            colunas += ["Descrição5", "Fonte5", "Link5"]
        if "shopping" in sources:
            colunas += ["Descrição6", "Fonte6", "Link6"]
        if "americanas" in sources:
            colunas += ["Descrição7", "Fonte7", "Link7"]

        saida_df = pd.DataFrame(resultados, columns=colunas)
        saida_df.to_excel(output_path, index=False)
        emit("log", message=f"Arquivo salvo em: {output_path}")
        emit("done", output=output_path, count=len(resultados))
    except Exception as e:
        emit("log", message=f"Erro inesperado: {e}")
        emit("log", message=traceback.format_exc())
        emit("done", output=output_path if 'output_path' in locals() else "", count=0)
        sys.exit(99)


if __name__ == "__main__":
    main()
