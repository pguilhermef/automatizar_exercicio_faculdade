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

if not os.path.exists(".env"):
    print("[ERRO] Arquivo .env não encontrado!")
    print()
    print("Para usar este script, crie um arquivo .env na mesma pasta com:")
    print("  EMAIL=seu_email@descomplica.com")
    print("  SENHA=sua_senha")
    print()
    print("Ou copie o .env.example e renomeie para .env")
    input("\nPressione ENTER para sair...")
    exit(1)

if not EMAIL or not SENHA:
    print("[ERRO] EMAIL ou SENHA não configurados no .env!")
    print()
    print("Abra o arquivo .env e preencha:")
    print("  EMAIL=seu_email@descomplica.com")
    print("  SENHA=sua_senha")
    input("\nPressione ENTER para sair...")
    exit(1)

BASE_URL = "https://aulas.descomplica.com.br"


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


def fechar_popup_avaliacao(driver):
    """Fecha o popup de avaliação que aparece no início de cada iteração."""
    try:
        driver.execute_script("""
            var btn = document.getElementById('interactive-close-button');
            if (btn) btn.click();
        """)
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


def obter_modulos(driver):
    """Detecta todos os módulos/cursos disponíveis na conta do usuário."""
    print("\n[INFO] Detectando módulos disponíveis...")
    driver.get(f"{BASE_URL}/graduacao")
    esperar_carregamento(driver)
    time.sleep(5)

    modulos = driver.execute_script("""
        var links = document.querySelectorAll('a[href*="/graduacao/"]');
        var result = [];
        var seen = {};
        links.forEach(function(a) {
            var href = a.href;
            // Filtrar apenas links de cursos (não subpáginas como /disciplinas)
            var match = href.match(/\/graduacao\/([^\/]+)\/?$/);
            if (match && !seen[match[1]]) {
                seen[match[1]] = true;
                var nome = a.textContent.trim() || match[1];
                result.push({href: href, slug: match[1], nome: nome});
            }
        });
        return result;
    """)

    return modulos


def selecionar_modulo(driver):
    """Lista módulos e permite ao usuário escolher qual processar."""
    modulos = obter_modulos(driver)

    if not modulos:
        # Fallback: tentar pegar da URL atual após login
        url_atual = driver.current_url
        if "/graduacao/" in url_atual:
            slug = url_atual.split("/graduacao/")[1].strip("/").split("/")[0]
            print(f"[INFO] Módulo detectado pela URL: {slug}")
            return f"{BASE_URL}/graduacao/{slug}/disciplinas"
        print("[ERRO] Nenhum módulo encontrado.")
        return None

    print(f"\n[INFO] {len(modulos)} módulo(s) encontrado(s):")
    print("-" * 40)
    for i, m in enumerate(modulos, 1):
        print(f"  {i}. {m['nome']}")
    print(f"  0. TODOS os módulos")
    print("-" * 40)

    while True:
        try:
            escolha = input("\nEscolha o módulo (número): ").strip()
            escolha = int(escolha)
            if escolha == 0:
                return [f"{BASE_URL}/graduacao/{m['slug']}/disciplinas" for m in modulos]
            if 1 <= escolha <= len(modulos):
                slug = modulos[escolha - 1]['slug']
                return [f"{BASE_URL}/graduacao/{slug}/disciplinas"]
            print("Número inválido. Tente novamente.")
        except ValueError:
            print("Digite um número válido.")


def obter_turmas(driver, disciplinas_url):
    """Obtém a lista de URLs das turmas/disciplinas do módulo."""
    print(f"\n[INFO] Navegando para disciplinas...")
    driver.get(disciplinas_url)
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


def obter_exercicios_pendentes(driver, turma_url):
    """
    Vai para a página da turma e identifica quais exercícios ainda NÃO estão verdes.
    Retorna lista de aulas (URLs) com exercícios pendentes e total de pendentes.
    """
    driver.get(turma_url)
    esperar_carregamento(driver)
    time.sleep(5)

    # Verificar status dos exercícios na página da turma
    # Os ícones verdes têm classes/SVGs diferentes dos pendentes
    info = driver.execute_script("""
        var aulas = document.querySelectorAll('a[href*="/aula/"]');
        var result = [];
        aulas.forEach(function(a) {
            var container = a.closest('.topic-item, .class-item, [class*="item"]') || a.parentElement;
            var icons = container ? container.querySelectorAll('svg, .icon, [class*="check"], [class*="done"], [class*="complete"]') : [];
            var isCompleted = false;
            // Verificar se tem ícone verde/check
            if (container) {
                var html = container.innerHTML.toLowerCase();
                isCompleted = html.includes('check') || html.includes('#00c48c') || 
                             html.includes('completed') || html.includes('done');
            }
            result.push({
                href: a.href,
                completed: isCompleted
            });
        });
        return result;
    """)

    pendentes = [item["href"] for item in info if not item["completed"]]
    total = len(info)
    feitos = total - len(pendentes)

    print(f"  [STATUS] {feitos}/{total} aulas concluídas, {len(pendentes)} pendentes")
    return pendentes


def obter_itens_menu(driver):
    """
    Obtém todos os itens do menu lateral da aula.
    Retorna lista de dicts com tipo (video/texto/exercicio), título e índice.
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

    itens = []
    for item in menu_info:
        titulo_lower = item["title"].lower()
        if "exerc" in titulo_lower:
            tipo = "exercicio"
        elif "leitura" in titulo_lower or "texto" in titulo_lower or "ebook" in titulo_lower:
            tipo = "texto"
        else:
            tipo = "video"
        itens.append({
            "tipo": tipo,
            "title": item["title"],
            "desc": item["desc"],
            "classes": item["classes"],
            "index": item["index"]
        })

    return itens


def clicar_item_menu(driver, index):
    """Clica em um item do menu pelo índice."""
    fechar_popup_avaliacao(driver)
    driver.execute_script(f"""
        var items = document.querySelectorAll('.video-menu__item');
        if (items[{index}]) items[{index}].click();
    """)
    time.sleep(5)
    fechar_popup_avaliacao(driver)


def processar_video(driver, item):
    """Processa item de vídeo - basta clicar nele (já feito antes de chamar)."""
    print(f"    [VIDEO] {item['title'][:60]} - clicado ✓")
    # Não precisa assistir, só registrar a visualização
    time.sleep(2)


def processar_texto(driver, item):
    """Processa item de texto/leitura - clicar no botão de concluir no final."""
    print(f"    [TEXTO] {item['title'][:60]}")
    time.sleep(3)

    # Tentar clicar no botão de marcar como lido (variações comuns)
    clicou = driver.execute_script("""
        // Procurar botão de conclusão no final da página
        var buttons = document.querySelectorAll('button, a.btn, a.button');
        for (var i = 0; i < buttons.length; i++) {
            var text = buttons[i].textContent.trim().toLowerCase();
            if (text.includes('conclu') || text.includes('li e entendi') || 
                text.includes('lido') || text.includes('finalizar') ||
                text.includes('próxim') || text.includes('proxim') ||
                text.includes('continuar') || text.includes('marcar')) {
                if (buttons[i].offsetParent !== null) {
                    buttons[i].click();
                    return text;
                }
            }
        }
        // Tentar btn-primary genérico no final
        var primary = document.querySelector('.btn-primary, .button--primary');
        if (primary && primary.offsetParent !== null) {
            primary.click();
            return 'btn-primary';
        }
        return '';
    """)

    if clicou:
        print(f"      -> Botão clicado: '{clicou}' ✓")
    else:
        print(f"      -> Nenhum botão de conclusão encontrado")
    time.sleep(2)


def resolver_questoes(driver):
    """
    Resolve todas as questões do exercício selecionando a alternativa mais longa.
    Retorna o número de questões respondidas.
    """
    respondidas = 0

    # Descobrir total de questões pela paginação
    total_questoes = driver.execute_script("""
        var items = document.querySelectorAll('.pagination__item');
        return items.length;
    """)
    if total_questoes == 0:
        total_questoes = 6  # fallback

    print(f"    [INFO] Total de questões detectadas: {total_questoes}")

    for q_idx in range(total_questoes):
        time.sleep(2)

        # Navegar para a questão via paginação (clicar no item correspondente)
        if q_idx > 0:
            driver.execute_script(f"""
                var items = document.querySelectorAll('.pagination__item');
                if (items[{q_idx}]) items[{q_idx}].click();
            """)
            time.sleep(3)

        # Buscar alternativas da questão atual
        alternativas = driver.find_elements(By.CSS_SELECTOR, "li.question__alternative")

        if not alternativas:
            print(f"    [INFO] Questão {q_idx + 1}: sem alternativas. Pode já estar respondida.")
            continue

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

        print(f"    Q{q_idx + 1}: {pergunta[:80]}")
        print(f"    -> Opção {melhor_idx + 1}/{len(alternativas)}: '{textos[melhor_idx][:60]}...' ({maior_len} chars)")

        # Clicar na alternativa
        try:
            driver.execute_script("arguments[0].click();", alternativas[melhor_idx])
        except Exception as e:
            print(f"    [WARN] Erro ao clicar alternativa: {e}")
            continue

        time.sleep(2)

        # Clicar no botão "Confirmar resposta" (aparece habilitado após selecionar)
        confirmou = driver.execute_script("""
            var btn = document.querySelector('button.btn-primary.btn-wide.button--wide--enabled');
            if (btn && btn.offsetParent !== null) {
                btn.click();
                return true;
            }
            // Fallback: qualquer botão com texto "Confirmar"
            var buttons = document.querySelectorAll('button.btn-primary');
            for (var i = 0; i < buttons.length; i++) {
                if (buttons[i].textContent.trim().toLowerCase().includes('confirmar')) {
                    buttons[i].click();
                    return true;
                }
            }
            return false;
        """)

        if confirmou:
            print(f"      -> Confirmado ✓")
        else:
            print(f"      -> [WARN] Botão confirmar não encontrado")

        time.sleep(3)
        respondidas += 1

    return respondidas


def processar_aula(driver, aula_url):
    """
    Entra na aula e processa TODOS os itens do menu:
    - Vídeo: clica para registrar visualização
    - Texto: clica no botão de concluir
    - Exercício: responde as questões
    """
    driver.get(aula_url)
    time.sleep(15)  # SPA da aula demora para carregar

    aula_nome = aula_url.split("/aula/")[1] if "/aula/" in aula_url else aula_url
    print(f"\n  [AULA] {aula_nome}")

    itens = obter_itens_menu(driver)

    if not itens:
        print("    [WARN] Nenhum item encontrado no menu.")
        return 0

    print(f"    [INFO] {len(itens)} item(ns) no menu")
    questoes_respondidas = 0

    for item in itens:
        # Verificar se o item já foi concluído (classes done/completed/checked)
        classes_lower = item["classes"].lower()
        ja_feito = any(x in classes_lower for x in ["done", "completed", "checked", "finished"])

        if ja_feito and item["tipo"] == "exercicio":
            print(f"    [EXERCICIO] {item['title'][:50]} - já respondido, pulando ✓")
            continue

        # Clicar no item do menu
        clicar_item_menu(driver, item["index"])

        if item["tipo"] == "video":
            processar_video(driver, item)

        elif item["tipo"] == "texto":
            processar_texto(driver, item)

        elif item["tipo"] == "exercicio":
            print(f"    [EXERCICIO] {item['title']}")
            # Verificar se as questões carregaram
            time.sleep(3)
            alternativas = driver.find_elements(By.CSS_SELECTOR, "li.question__alternative")
            if alternativas:
                respondidas = resolver_questoes(driver)
                questoes_respondidas += respondidas
                print(f"      -> {respondidas} questões respondidas.")
            else:
                print(f"      -> Exercício não carregou ou já foi feito.")

    return questoes_respondidas


def main():
    """Função principal."""
    print("=" * 60)
    print("  AUTOMATIZADOR DE AULAS E EXERCÍCIOS - DESCOMPLICA")
    print("  Estratégia: passar por todas as aulas + exercícios")
    print("  Exercícios: selecionar alternativa com maior texto")
    print("=" * 60)

    driver = criar_driver()
    total_respondidas = 0

    try:
        fazer_login(driver)

        # Selecionar módulo
        disciplinas_urls = selecionar_modulo(driver)
        if not disciplinas_urls:
            print("[ERRO] Nenhum módulo selecionado.")
            return

        for disciplinas_url in disciplinas_urls:
            turmas = obter_turmas(driver, disciplinas_url)

            for turma_url in turmas:
                turma_nome = turma_url.split("/turma/")[1] if "/turma/" in turma_url else turma_url
                print(f"\n{'='*60}")
                print(f"[TURMA] {turma_nome}")
                print(f"{'='*60}")

                # Primeiro: obter todas as aulas e processar cada uma
                aulas = obter_aulas_da_turma(driver, turma_url)

                for aula_url in aulas:
                    respondidas = processar_aula(driver, aula_url)
                    total_respondidas += respondidas

                    # Após cada aula com exercício, voltar e verificar status
                    if respondidas > 0:
                        print(f"\n  [VERIFICAÇÃO] Voltando à turma para checar status...")
                        driver.get(turma_url)
                        esperar_carregamento(driver)
                        time.sleep(5)
                        fechar_popup_avaliacao(driver)

                        # Contar exercícios pendentes na página
                        status = driver.execute_script("""
                            var checks = document.querySelectorAll('[class*="check"], [fill="#00C48C"], .completed-icon');
                            var total = document.querySelectorAll('a[href*="/aula/"]').length;
                            return {checks: checks.length, total: total};
                        """)
                        print(f"  [STATUS] Progresso na turma: ~{status['checks']} concluídos de {status['total']} aulas")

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
