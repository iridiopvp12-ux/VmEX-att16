# att/app/app_controller.py

import sys
import FreeSimpleGUI as sg
from pathlib import Path
import json
from typing import List, Optional, Any
import traceback
import logging # <-- 1. IMPORTADO LOGGING
from datetime import datetime # <-- 2. IMPORTAR DATETIME

# --- Bloco de Segurança de Importação ---
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# --- 3. IMPORTAR A FUNÇÃO DE LOGGING DO NOVO ARQUIVO ---
try:
    from app.logging_config import setup_logging
except ImportError as e:
    logging.error(f"FALHA CRÍTICA: app_controller não pôde importar 'setup_logging' do logging_config. {e}")
    # Cria uma função dummy para não quebrar
    def setup_logging(*args, **kwargs):
        logging.error(f"Função setup_logging não importada: {e}")


# --- Importações da Estrutura da Aplicação (usando 'app.') ---
try:
    from app.constants import TOOL_ANALYZER, TOOL_SPED_FILTER, TOOL_ADMIN_MENU, TOOL_ADMIN_EMPRESAS
    from app.config import ConfigLoader
    from app.auth import AuthManager
    from app.ui.login_window import LoginWindow
    from app.ui.menu_window import MenuWindow
    from app.ui.analyzer_window import AnalyzerWindow
    from app.ui.admin_window import AdminWindow
    from app.ui.admin_menu_window import AdminMenuWindow
    from app.ui import sped_filter_window
    from app.ui.utils import show_popup

except ImportError as e:
    show_popup("Erro de Importação", f"Erro crítico de importação no Controlador:\n{e}\n\n"
                   f"Verifique as dependências e a estrutura de pastas.\n"
                   f"Python Path atual: {sys.path}", popup_type='error')
    logging.critical(f"Erro de importação no app_controller: {e}")
    logging.critical(traceback.format_exc(), exc_info=True)
    sys.exit(1)


class AppController:
    """
    Classe principal que gerencia o ciclo de vida e o fluxo da aplicação.
    """
    def __init__(self, config: ConfigLoader) -> None:
        self.config: ConfigLoader = config
        self.logged_in_user: str | None = None
        self.user_permissions: List[str] = []
        try:
            self.authenticator: AuthManager = AuthManager(
                # --- MODIFICAÇÃO: Corrigido de 'self.config.db_path' para 'self.config.db_usuarios_path' ---
                self.config.db_usuarios_path,
                self.config.admin_user
            )
        except Exception as e:
            show_popup("Erro de Autenticação", f"Erro ao inicializar o AuthManager:\n{e}", popup_type='error')
            logging.critical(traceback.format_exc(), exc_info=True)
            sys.exit(1)


    def run(self) -> None:
        """Inicia o loop principal da aplicação (Login -> Menu)."""
        if not self.config or not self.authenticator:
            logging.error("Falha na inicialização do controller (config ou auth). Encerrando.")
            show_popup("Erro de Inicialização", "Falha na inicialização do controller (config ou auth). Encerrando.", popup_type='error')
            return
        try:
            while True:
                login_win = LoginWindow(self.config, self.authenticator)
                username, permissions = login_win.run()

                logging.debug(f"DEBUG: Login bem-sucedido. Usuário: '{username}', Permissões carregadas: {permissions}")

                if not username:
                    break # Usuário fechou a janela de login
                    
                # --- 4. RECONFIGURA O LOGGING COM O USUÁRIO ---
                logging.info(f"Usuário '{username}' logado. Reconfigurando logging...")
                setup_logging(self.config.log_directory_path, self.config.log_level, username)
                # logging.current_user = username # Esta linha pode dar erro se 'logging' não tiver 'current_user'
                # --- FIM DA ADIÇÃO ---

                self.logged_in_user = username
                self.user_permissions = permissions

                menu_win = MenuWindow(self.config, self.logged_in_user, self.user_permissions)
                wants_to_logout = menu_win.run(self)

                # --- 5. RECONFIGURA O LOGGING PARA "SYSTEM" NO LOGOUT ---
                logging.info(f"Usuário '{username}' fazendo logout. Resetando logging para 'SYSTEM'.")
                setup_logging(self.config.log_directory_path, self.config.log_level, "SYSTEM")
                # logging.current_user = 'SYSTEM' # Esta linha pode dar erro se 'logging' não tiver 'current_user'
                # --- FIM DA ADIÇÃO ---

                if not wants_to_logout:
                    break # Usuário fechou o menu principal
            
            logging.info("Aplicação encerrada.") # Log de encerramento
            
        except Exception as e:
            logging.critical(f"Erro inesperado no loop principal do AppController:\n{traceback.format_exc()}", exc_info=True)
            logging.critical(f"Erro inesperado no loop principal do AppController:")
            logging.critical(traceback.format_exc(), exc_info=True)
            show_popup("Erro Fatal", f"Erro inesperado na aplicação:\n{e}", popup_type='error')

    def _launch_tool(self, tool_key: str) -> None:
        """
        Inicia a janela da ferramenta correspondente à key do botão clicado no menu.
        Verifica as permissões antes de abrir a janela.
        """
        logging.info(f"Tentando iniciar ferramenta: {tool_key}") # <- Log mais informativo

        if not self.logged_in_user or not self.config:
            sg.popup_error("Erro de autenticação ou configuração.", title="Erro")
            logging.error("[ERROR] _launch_tool: Usuário não logado ou config ausente.")
            return

        logging.debug(f"[DEBUG] Tentando iniciar ferramenta: {tool_key} com permissões: {self.user_permissions}")

        try:
            if tool_key == TOOL_ANALYZER:
                if 'run_analysis' in self.user_permissions:
                    logging.info("[INFO] Abrindo AnalyzerWindow...")
                    analyzer = AnalyzerWindow(self.config, self.logged_in_user, self.user_permissions)
                    analyzer.run()
                    logging.info("[INFO] AnalyzerWindow fechada.")
                else:
                    logging.warning(f"Usuário '{self.logged_in_user}' sem permissão 'run_analysis'.")
                    sg.popup_notify("Você não tem permissão para acessar esta ferramenta.", title="Acesso Negado")



            elif tool_key == TOOL_SPED_FILTER:
                if 'run_filtro_sped' in self.user_permissions:
                    logging.info("[INFO] Abrindo SpedFilterWindow...")
                    sped_filter = sped_filter_window.SpedFilterWindow(
                        self.config, self.logged_in_user
                    )
                    sped_filter.run()
                    logging.info("[INFO] SpedFilterWindow fechada.")
                else:
                    logging.warning(f"Usuário '{self.logged_in_user}' sem permissão 'run_filtro_sped'.")
                    sg.popup_notify("Você não tem permissão para acessar esta ferramenta.", title="Acesso Negado")

            elif tool_key == TOOL_ADMIN_MENU:
                if 'manage_users' in self.user_permissions or 'view_logs' in self.user_permissions:
                    logging.info("[INFO] Abrindo AdminMenuWindow...")
                    admin_menu = AdminMenuWindow(self.config, self.logged_in_user)
                    admin_menu.run()
                    logging.info("[INFO] AdminMenuWindow fechada.")
                else:
                    logging.warning(f"Usuário '{self.logged_in_user}' sem permissão 'manage_users' ou 'view_logs'.")
                    sg.popup_notify("Você não tem permissão para acessar o painel admin.", title="Acesso Negado")

            else:
                if tool_key != TOOL_ADMIN_EMPRESAS: # -ADMIN_EMPRESAS- é tratado no menu_window
                    logging.warning(f"Ferramenta '{tool_key}' não reconhecida pelo AppController.")
                    sg.popup_no_wait(f"Ferramenta '{tool_key}' não reconhecida ou em desenvolvimento.",
                                     title="Aviso", background_color=sg.theme_background_color(), text_color=sg.theme_text_color())

        except Exception as e:
            logging.critical(f"Erro CRÍTICO ao iniciar ou rodar a ferramenta {tool_key}:\n{traceback.format_exc()}", exc_info=True)
            logging.critical(f"Erro CRÍTICO ao iniciar ou rodar a ferramenta {tool_key}:")
            logging.critical(traceback.format_exc(), exc_info=True)
            sg.popup_error(f"Ocorreu um erro CRÍTICO ao tentar abrir ou rodar a ferramenta '{tool_key}':\n\n{e}\n\nConsulte o terminal para mais detalhes.", title="Erro da Ferramenta")