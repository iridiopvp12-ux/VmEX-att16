# att/app/ui/utils.py

import FreeSimpleGUI as sg
from typing import Literal

PopupType = Literal['error', 'warning', 'info', 'success', 'notify']

def show_popup(title: str, message: str, popup_type: PopupType = 'info'):
    """
    Exibe um pop-up padronizado com base no tipo especificado.

    :param title: O título da janela do pop-up.
    :param message: A mensagem a ser exibida.
    :param popup_type: O tipo de pop-up ('error', 'warning', 'info', 'success', 'notify').
    """
    if popup_type == 'error':
        sg.popup_error(message, title=title)
    elif popup_type == 'warning':
        sg.popup_warning(message, title=title)
    elif popup_type == 'info':
        sg.popup(message, title=title)
    elif popup_type == 'success':
        sg.popup_ok(message, title=title)
    elif popup_type == 'notify':
        sg.popup_notify(message, title=title)
    else:
        # Fallback para o pop-up padrão caso um tipo inválido seja fornecido
        sg.popup(message, title=title)
