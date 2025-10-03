import time
import re
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- Configuração do Chrome ---
chrome_options = Options()
chrome_options.add_argument("--start-minimized")
service = Service("./chromedriver/chromedriver.exe")  # ajuste caminho
driver = webdriver.Chrome(service=service, options=chrome_options)

# --- Abrir site principal ---
site_principal = "https://jornadanasestrelasepisodiosmidia.blogspot.com/2017/07/assistir-online-star-trek-nova-geracao.html"
driver.get(site_principal)

# --- Perguntar temporada ---
temporada_num = int(input("Qual temporada deseja baixar? (1 a 7): ").strip())

# --- Buscar episódios da temporada dinamicamente ---
divs = driver.find_elements(By.XPATH, '//div[@style="text-align: center;"]')
temporada_atual = 1
episodios_por_temporada = {i: [] for i in range(1, 8)}

for div in divs:
    try:
        b_tag = div.find_element(By.TAG_NAME, "b")
        texto_b = b_tag.text.strip()

        if "Temporada" in texto_b:
            match = re.search(r'(\d+)', texto_b)
            if match:
                temporada_atual = int(match.group(1))
        elif b_tag.find_elements(By.TAG_NAME, "a"):
            a_tag = b_tag.find_element(By.TAG_NAME, "a")
            href = a_tag.get_attribute("href")
            episodios_por_temporada[temporada_atual].append(href)
    except:
        continue

episodios_escolhidos = episodios_por_temporada.get(temporada_num, [])
print(f"Encontrados {len(episodios_escolhidos)} episódios na temporada {temporada_num}")

# --- Iterar e baixar cada episódio ---
for idx, ep_link in enumerate(episodios_escolhidos, 1):
    driver.get(ep_link)
    try:
        # Esperar pelo menos um iframe aparecer
        WebDriverWait(driver, 15).until(
            EC.presence_of_all_elements_located((By.TAG_NAME, "iframe"))
        )
        iframes = driver.find_elements(By.TAG_NAME, "iframe")

        # --- Extrair todos os drive ids ---
        drive_ids = []
        for iframe in iframes:
            src = iframe.get_attribute("src")
            match = re.search(r'/d/([a-zA-Z0-9_-]+)/', src)
            if match:
                drive_ids.append(match.group(1))

        if not drive_ids:
            print(f"[ERRO] Nenhum drive_id encontrado no episódio {idx}: {ep_link}")
            continue

        # --- Tentar baixar por cada drive id ---
        download_realizado = False
        for drive_id in drive_ids:
            download_url = f"https://drive.usercontent.google.com/download?id={drive_id}&export=download"
            driver.execute_script(f"window.open('{download_url}', '_blank')")
            driver.switch_to.window(driver.window_handles[-1])

            try:
                btn = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "uc-download-link"))
                )
                btn.click()
                print(f"[OK] Download iniciado para Ep{idx} via botão (id={drive_id})")
                download_realizado = True
                time.sleep(5)  # dar tempo para iniciar download
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
                break  # saiu do loop pois conseguiu baixar
            except TimeoutException:
                print(f"[INFO] Botão não encontrado no id {drive_id} para Ep{idx}. Tentando próximo id...")
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
                continue

        if not download_realizado:
            print(f"[ERRO] Nenhum botão de download encontrado para Ep{idx}. Pulando episódio.")

    except TimeoutException:
        print(f"[ERRO] Timeout - não encontrou iframes no episódio {idx}: {ep_link}")
    except NoSuchElementException:
        print(f"[ERRO] Elemento não encontrado no episódio {idx}: {ep_link}")
    except Exception as e:
        print(f"[ERRO] Erro inesperado no episódio {idx}: {ep_link}")
        print("Detalhes:", repr(e))

print("Todos os episódios processados. O navegador permanecerá aberto.")
input("Pressione Enter para fechar o navegador...")
driver.quit()
