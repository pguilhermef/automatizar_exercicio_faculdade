import os
import time
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    ElementClickInterceptedException,
    StaleElementReferenceException,
)
from webdriver_manager.chrome import ChromeDriverManager

load_dotenv()

EMAIL = os.getenv("EMAIL")
SENHA = os.getenv("SENHA")

BASE_URL = "https://aulas.descomplica.com.br"
DISCIPLINAS_URL = f"{BASE_URL}/graduacao/analise-e-desenvolvimento-de-sistemas/disciplinas"


def criar_driver():
    """Cria e retorna o driver do Chrome com configurações."""
    options = Options()
    # headless=False para acompanhar visualmente
    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.implicitly_wait(5)
    return driver


def fazer_login(driver):
    """Realiza o login no portal Descomplica."""
    print("[INFO] Acessando página de login...")
    driver.get(f"{BASE_URL}/login")
    wait = WebDriverWait(driver, 20)

    # Preencher email
    campo_email = wait.until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='email'], input[name='email'], input[placeholder*='mail']"))
    )
    campo_email.clear()
    campo_email.send_keys(EMAIL)
    print(f"[INFO] Email preenchido: {EMAIL}")

    # Preencher senha
    campo_senha = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
    campo_senha.clear()
    campo_senha.send_keys(SENHA)
    print("[INFO] Senha preenchida.")

    # Clicar no botão de login
    botao_login = wait.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit'], button[class*='login'], button[class*='enter']"))
    )
    botao_login.click()
    print("[INFO] Botão de login clicado. Aguardando redirecionamento...")

    # Aguardar login ser concluído (esperar sair da página de login)
    time.sleep(5)
    wait.until(lambda d: "/login" not in d.current_url)
    print(f"[INFO] Login realizado com sucesso! URL atual: {driver.current_url}")


def navegar_para_disciplinas(driver):
    """Navega até a página de disciplinas."""
    print("[INFO] Navegando para página de disciplinas...")
    driver.get(DISCIPLINAS_URL)
    time.sleep(3)
    print(f"[INFO] Página de disciplinas carregada: {driver.current_url}")


def encontrar_exercicios_pendentes(driver):
    """
    Encontra exercícios que ainda não foram completados.
    Exercícios completos têm ícone verde/check. Pendentes não têm.
    """
    wait = WebDriverWait(driver, 15)
    exercicios_pendentes = []

    try:
        # Procurar a seção de exercícios na página
        # Os exercícios aparecem como ícones circulares - verdes = feitos, outros = pendentes
        secao_exercicios = wait.until(
            EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Exercícios') or contains(text(), 'Exercicios')]"))
        )
        print("[INFO] Seção de exercícios encontrada.")

        # Encontrar todos os links/botões de exercícios
        # Na interface do Descomplica, exercícios pendentes geralmente têm um estilo diferente
        exercicios = driver.find_elements(By.CSS_SELECTOR, "a[href*='exercicio'], a[href*='exercise'], [class*='exercise'], [class*='exercicio']")

        if not exercicios:
            # Tentar encontrar por estrutura alternativa - ícones na seção de exercícios
            exercicios = driver.find_elements(By.CSS_SELECTOR, "[class*='activity'] a, [class*='lesson'] a")

        print(f"[INFO] Total de exercícios encontrados: {len(exercicios)}")

        for ex in exercicios:
            try:
                # Verificar se não está completo (sem classe de "done", "completed", "check")
                classes = ex.get_attribute("class") or ""
                parent_classes = ex.find_element(By.XPATH, "..").get_attribute("class") or ""
                all_classes = classes + " " + parent_classes

                is_completed = any(
                    word in all_classes.lower()
                    for word in ["done", "completed", "checked", "success", "green"]
                )

                if not is_completed:
                    href = ex.get_attribute("href")
                    if href:
                        exercicios_pendentes.append(href)
                        print(f"[INFO] Exercício pendente encontrado: {href}")
            except StaleElementReferenceException:
                continue

    except TimeoutException:
        print("[WARN] Não encontrou seção de exercícios com seletor padrão. Tentando abordagem alternativa...")

    return exercicios_pendentes


def resolver_exercicio(driver):
    """
    Resolve um exercício escolhendo sempre a opção com a maior frase.
    """
    wait = WebDriverWait(driver, 15)
    questoes_respondidas = 0

    while True:
        try:
            time.sleep(2)

            # Encontrar as opções de resposta
            opcoes = wait.until(
                EC.presence_of_all_elements_located(
                    (By.CSS_SELECTOR, "[class*='option'], [class*='alternative'], [class*='answer'], [role='radio'], [class*='choice']")
                )
            )

            if not opcoes:
                print("[INFO] Nenhuma opção encontrada. Pode ter terminado o exercício.")
                break

            # Escolher a opção com o texto mais longo
            maior_texto = ""
            melhor_opcao = None

            for opcao in opcoes:
                texto = opcao.text.strip()
                if len(texto) > len(maior_texto):
                    maior_texto = texto
                    melhor_opcao = opcao

            if melhor_opcao:
                print(f"[INFO] Selecionando opção com maior texto ({len(maior_texto)} chars): '{maior_texto[:80]}...'")
                try:
                    melhor_opcao.click()
                except ElementClickInterceptedException:
                    driver.execute_script("arguments[0].click();", melhor_opcao)

                questoes_respondidas += 1
                time.sleep(1)

                # Tentar clicar em "Confirmar", "Próximo", "Enviar", etc.
                botoes_avancar = driver.find_elements(
                    By.XPATH,
                    "//button[contains(text(), 'Confirm') or contains(text(), 'confirm') or "
                    "contains(text(), 'Próxim') or contains(text(), 'proxim') or "
                    "contains(text(), 'Enviar') or contains(text(), 'enviar') or "
                    "contains(text(), 'Responder') or contains(text(), 'responder') or "
                    "contains(text(), 'Next') or contains(text(), 'next') or "
                    "contains(text(), 'Continuar') or contains(text(), 'continuar')]"
                )

                if botoes_avancar:
                    for botao in botoes_avancar:
                        try:
                            if botao.is_displayed() and botao.is_enabled():
                                botao.click()
                                print("[INFO] Botão de avançar clicado.")
                                time.sleep(2)
                                break
                        except (ElementClickInterceptedException, StaleElementReferenceException):
                            continue
                else:
                    print("[WARN] Nenhum botão de avançar encontrado.")
                    time.sleep(2)
            else:
                print("[WARN] Nenhuma opção válida encontrada.")
                break

        except TimeoutException:
            print("[INFO] Timeout ao buscar opções. Exercício possivelmente finalizado.")
            break
        except Exception as e:
            print(f"[ERROR] Erro ao resolver questão: {e}")
            break

    print(f"[INFO] Total de questões respondidas neste exercício: {questoes_respondidas}")
    return questoes_respondidas


def percorrer_aulas_e_exercicios(driver):
    """
    Percorre as aulas de cada disciplina e resolve os exercícios pendentes.
    """
    wait = WebDriverWait(driver, 15)
    total_respondidas = 0

    try:
        # Na página de disciplinas, encontrar os módulos/disciplinas disponíveis
        # Primeiro, vamos clicar em cada disciplina que tem exercícios pendentes
        disciplinas = driver.find_elements(
            By.CSS_SELECTOR, "[class*='discipline'], [class*='subject'], [class*='card'], a[href*='disciplina']"
        )

        if not disciplinas:
            # Tentar links que levam para aulas
            disciplinas = driver.find_elements(By.CSS_SELECTOR, "a[href*='/aula'], a[href*='/lesson']")

        print(f"[INFO] Disciplinas/aulas encontradas: {len(disciplinas)}")

        # Coletar os hrefs primeiro para evitar stale elements
        links_disciplinas = []
        for disc in disciplinas:
            href = disc.get_attribute("href")
            if href:
                links_disciplinas.append(href)

        for link in links_disciplinas:
            try:
                print(f"\n[INFO] Acessando: {link}")
                driver.get(link)
                time.sleep(3)

                # Dentro da disciplina, procurar aulas com exercícios
                aulas = driver.find_elements(
                    By.CSS_SELECTOR, "a[href*='exercicio'], a[href*='exercise'], [class*='exercise-link']"
                )

                if not aulas:
                    # Tentar encontrar itens de navegação lateral ou lista de aulas
                    aulas = driver.find_elements(
                        By.CSS_SELECTOR, "[class*='lesson-item'] a, [class*='aula'] a, nav a[href*='aula']"
                    )

                links_aulas = [a.get_attribute("href") for a in aulas if a.get_attribute("href")]
                print(f"[INFO] Aulas encontradas: {len(links_aulas)}")

                for link_aula in links_aulas:
                    try:
                        driver.get(link_aula)
                        time.sleep(3)
                        respondidas = resolver_exercicio(driver)
                        total_respondidas += respondidas
                    except Exception as e:
                        print(f"[ERROR] Erro na aula {link_aula}: {e}")
                        continue

            except Exception as e:
                print(f"[ERROR] Erro na disciplina {link}: {e}")
                continue

    except Exception as e:
        print(f"[ERROR] Erro ao percorrer disciplinas: {e}")

    return total_respondidas


def main():
    """Função principal do script."""
    print("=" * 60)
    print("  AUTOMATIZADOR DE EXERCÍCIOS - DESCOMPLICA")
    print("=" * 60)

    driver = criar_driver()

    try:
        fazer_login(driver)
        navegar_para_disciplinas(driver)

        # Estratégia: navegar pela página de disciplinas e encontrar exercícios pendentes
        print("\n[INFO] Buscando exercícios pendentes...")
        total = percorrer_aulas_e_exercicios(driver)

        print("\n" + "=" * 60)
        print(f"  CONCLUÍDO! Total de questões respondidas: {total}")
        print("=" * 60)

    except Exception as e:
        print(f"\n[FATAL] Erro não tratado: {e}")
        import traceback
        traceback.print_exc()
    finally:
        input("\n[INFO] Pressione ENTER para fechar o navegador...")
        driver.quit()


if __name__ == "__main__":
    main()
