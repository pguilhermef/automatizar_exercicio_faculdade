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
    ElementClickInterceptedException,
)
from webdriver_manager.chrome import ChromeDriverManager

load_dotenv()

EMAIL = os.getenv("EMAIL")
SENHA = os.getenv("SENHA")

BASE_URL = "https://aulas.descomplica.com.br"
CURSO_PATH = "/graduacao/analise-e-desenvolvimento-de-sistemas"
DISCIPLINAS_URL = f"{BASE_URL}{CURSO_PATH}/disciplinas"


def criar_driver():
    """Cria e retorna o driver do Chrome."""
    options = Options()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-notifications")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.implicitly_wait(3)
    return driver


def fechar_banner_cookies(driver):
    """Remove o banner de cookies que bloqueia cliques."""
    try:
        driver.execute_script(
            "var el = document.getElementById('privacytools-banner-consent'); if(el) el.remove();"
        )
    except Exception:
        pass


def esperar_carregamento(driver, timeout=30):
    """Espera o loading do SPA desaparecer."""
    try:
        WebDriverWait(driver, timeout).until(
            EC.invisibility_of_element_located((By.CSS_SELECTOR, ".load-container"))
        )
    except TimeoutException:
        pass
    time.sleep(2)


def fazer_login(driver):
    """Realiza o login no portal Descomplica."""
    print("[INFO] Acessando página de login...")
    driver.get(f"{BASE_URL}/login")
    wait = WebDriverWait(driver, 20)

    time.sleep(2)
    fechar_banner_cookies(driver)

    campo_email = wait.until(
        EC.presence_of_element_located(
            (By.CSS_SELECTOR, "input[type='email'], input[name='email'], input[placeholder*='mail']")
        )
    )
    campo_email.clear()
    campo_email.send_keys(EMAIL)
    print(f"[INFO] Email preenchido: {EMAIL}")

    campo_senha = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
    campo_senha.clear()
    campo_senha.send_keys(SENHA)
    print("[INFO] Senha preenchida.")

    botao_login = wait.until(EC.element_to_be_clickable((By.ID, "signin-button")))
    try:
        botao_login.click()
    except ElementClickInterceptedException:
        driver.execute_script("arguments[0].click();", botao_login)

    print("[INFO] Aguardando login...")
    time.sleep(5)
    wait.until(lambda d: "/login" not in d.current_url)
    print(f"[OK] Login realizado! URL: {driver.current_url}")


def obter_turmas(driver):
    """Obtém a lista de URLs das turmas/disciplinas do módulo."""
    print("\n[INFO] Navegando para disciplinas...")
    driver.get(DISCIPLINAS_URL)
    esperar_carregamento(driver)
    time.sleep(3)

    turmas = driver.execute_script("""
        var links = document.querySelectorAll('a[href*="/turma/"]');
        var result = [];
        links.forEach(function(a) {
            var href = a.href;
            if (href && result.indexOf(href) === -1) {
                result.push(href);
            }
        });
        return result;
    """)

    print(f"[OK] {len(turmas)} turma(s) encontrada(s):")
    for t in turmas:
        print(f"  - {t.split('/turma/')[1]}")
    return turmas


def obter_aulas_da_turma(driver, turma_url):
    """Entra na turma e obtém a lista de URLs das aulas."""
    driver.get(turma_url)
    esperar_carregamento(driver)
    time.sleep(3)

    aulas = driver.execute_script("""
        var links = document.querySelectorAll('a[href*="/aula/"]');
        var result = [];
        links.forEach(function(a) {
            var href = a.href;
            if (href && result.indexOf(href) === -1) {
                result.push(href);
            }
        });
        return result;
    """)

    print(f"  [OK] {len(aulas)} aula(s) encontrada(s).")
    return aulas


def aula_tem_exercicio_pendente(driver):
    """
    Verifica se a aula atual tem um item 'Exercício' no menu.
    Retorna (tem_exercicio, indice_do_item).
    """
    menu_info = driver.execute_script("""
        var items = document.querySelectorAll('.video-menu__item');
        var result = [];
        items.forEach(function(item, idx) {
            var title = item.querySelector('.video-menu__item__title');
            var desc = item.querySelector('.video-menu__item__description');
            var classes = item.className || '';
            result.push({
                title: title ? title.textContent.trim() : '',
                desc: desc ? desc.textContent.trim() : '',
                classes: classes,
                index: idx
            });
        });
        return result;
    """)

    for item in menu_info:
        if "exerc" in item["title"].lower():
            if "done" in item["classes"] or "completed" in item["classes"]:
                return False, -1
            return True, item["index"]

    return False, -1


def clicar_exercicio(driver, index):
    """Clica no item de exercício pelo índice no menu."""
    driver.execute_script(f"""
        var items = document.querySelectorAll('.video-menu__item');
        if (items[{index}]) items[{index}].click();
    """)
    time.sleep(5)


def resolver_questoes(driver):
    """
    Resolve todas as questões do exercício selecionando a alternativa mais longa.
    Retorna o número de questões respondidas.
    """
    respondidas = 0
    max_questoes = 15  # Limite de segurança

    while respondidas < max_questoes:
        time.sleep(2)

        # Buscar alternativas da questão atual
        alternativas = driver.find_elements(By.CSS_SELECTOR, "li.question__alternative")

        if not alternativas:
            print("    [INFO] Nenhuma alternativa encontrada. Exercício finalizado.")
            break

        # Pegar o texto da pergunta
        pergunta = driver.execute_script("""
            var el = document.querySelector('.question__description__text');
            return el ? el.textContent.trim() : '';
        """)

        # Encontrar a alternativa com o texto mais longo
        maior_len = 0
        melhor_idx = 0
        textos = []

        for i, alt in enumerate(alternativas):
            texto = driver.execute_script(
                "return arguments[0].textContent.trim();", alt
            )
            textos.append(texto)
            if len(texto) > maior_len:
                maior_len = len(texto)
                melhor_idx = i

        print(f"    Q{respondidas + 1}: {pergunta[:80]}")
        print(f"    -> Opção {melhor_idx + 1}/{len(alternativas)}: '{textos[melhor_idx][:60]}...' ({maior_len} chars)")

        # Clicar na alternativa
        try:
            driver.execute_script("arguments[0].click();", alternativas[melhor_idx])
        except Exception as e:
            print(f"    [WARN] Erro ao clicar alternativa: {e}")
            break

        time.sleep(2)

        # Procurar botão de confirmar/enviar
        driver.execute_script("""
            var buttons = document.querySelectorAll('button');
            for (var i = 0; i < buttons.length; i++) {
                var text = buttons[i].textContent.trim().toLowerCase();
                if (text.includes('confirm') || text.includes('enviar') || 
                    text.includes('responder') || text.includes('próxim') ||
                    text.includes('proxim')) {
                    if (buttons[i].offsetParent !== null) {
                        buttons[i].click();
                        return true;
                    }
                }
            }
            return false;
        """)

        respondidas += 1
        time.sleep(3)

        # Tentar avançar para a próxima questão clicando no número da navegação
        proxima_clicada = driver.execute_script(f"""
            // Tentar clicar no próximo número na barra de navegação de questões
            var container = document.querySelector('.questions_hr, .questions__nav');
            if (!container) return false;
            var spans = container.querySelectorAll('span');
            // O próximo é o índice 'respondidas' (0-based)
            if (spans.length > {respondidas}) {{
                spans[{respondidas}].click();
                return true;
            }}
            return false;
        """)

        if not proxima_clicada:
            # Verificar se avançou automaticamente
            time.sleep(2)
            novas_alt = driver.find_elements(By.CSS_SELECTOR, "li.question__alternative")
            if not novas_alt:
                break

    return respondidas


def processar_aula(driver, aula_url):
    """
    Entra na aula, verifica se tem exercício pendente e resolve.
    """
    driver.get(aula_url)
    time.sleep(15)  # SPA da aula demora para carregar

    tem_exercicio, idx_exercicio = aula_tem_exercicio_pendente(driver)

    if not tem_exercicio:
        return 0

    aula_nome = aula_url.split("/aula/")[1] if "/aula/" in aula_url else aula_url
    print(f"\n  [EXERCICIO] Aula: {aula_nome}")

    clicar_exercicio(driver, idx_exercicio)

    # Verificar se as questões carregaram
    time.sleep(3)
    alternativas = driver.find_elements(By.CSS_SELECTOR, "li.question__alternative")
    if not alternativas:
        print("    [WARN] Exercício não carregou.")
        return 0

    return resolver_questoes(driver)


def main():
    """Função principal."""
    print("=" * 60)
    print("  AUTOMATIZADOR DE EXERCÍCIOS - DESCOMPLICA")
    print("  Estratégia: selecionar alternativa com maior texto")
    print("=" * 60)

    driver = criar_driver()
    total_respondidas = 0

    try:
        fazer_login(driver)
        turmas = obter_turmas(driver)

        for turma_url in turmas:
            turma_nome = turma_url.split("/turma/")[1] if "/turma/" in turma_url else turma_url
            print(f"\n{'='*60}")
            print(f"[TURMA] {turma_nome}")
            print(f"{'='*60}")

            aulas = obter_aulas_da_turma(driver, turma_url)

            for aula_url in aulas:
                respondidas = processar_aula(driver, aula_url)
                total_respondidas += respondidas
                if respondidas > 0:
                    print(f"    [TOTAL AULA] {respondidas} questões respondidas.")

        print(f"\n{'='*60}")
        print(f"  CONCLUÍDO! Total geral: {total_respondidas} questões respondidas")
        print(f"{'='*60}")

    except Exception as e:
        print(f"\n[FATAL] Erro: {e}")
        import traceback
        traceback.print_exc()
    finally:
        input("\n[INFO] Pressione ENTER para fechar o navegador...")
        driver.quit()


if __name__ == "__main__":
    main()
