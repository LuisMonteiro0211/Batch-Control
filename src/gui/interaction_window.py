"""
Módulo das janelas de interação (diálogos modais).

Define os tipos de diálogo (alerta, confirmação, erro e sucesso), a janela
base InteractionWindow, a variante com botão "Cancelar" e a factory usada
pelo restante da GUI.

Uso recomendado:
    >>> janela = FactoryInteractionWindow.confirm_window(master=frame, message="Confirmar?")
    >>> if janela.get_action():
    ...     ...  # usuário clicou em "Sim"
"""

from enum import Enum
from dataclasses import dataclass
from pathlib import Path
from typing import Dict

from PIL import Image
from customtkinter import CTkButton, CTkFrame, CTkImage, CTkLabel, CTkToplevel

from src.gui.theme.theme import COLORS, FONTS
from src.paths import icon_path

class DialogType(Enum):
    """Tipos de janela de interação disponíveis."""

    ALERT = "alert"
    CONFIRM = "confirm"
    ERROR = "error"
    SUCCESS = "success"

@dataclass(frozen=True)
class DialogSpec:
    """Aparência de um tipo de diálogo: ícone, título e texto do botão principal."""

    icon_path: Path
    header: str
    button_text: str

# Especificação visual de cada tipo de diálogo.
TYPES: Dict[DialogType, DialogSpec] = {
    DialogType.ALERT: DialogSpec(
        icon_path=icon_path("triangle-alert.png"),
        header="Alerta",
        button_text="Ok"
    ),

    DialogType.CONFIRM: DialogSpec(
        icon_path=icon_path("check.png"),
        header="Confirmação",
        button_text="Sim"
    ),

    DialogType.ERROR: DialogSpec(
        icon_path=icon_path("circle-x.png"),
        header="Erro",
        button_text="Ok"
    ),

    DialogType.SUCCESS: DialogSpec(
        icon_path=icon_path("check.png"),
        header="Sucesso",
        button_text="Ok"
    ),
}

class InteractionWindow(CTkToplevel):
    """
    Diálogo modal com ícone, título, mensagem e um botão de ação.

    O construtor só retorna depois que a janela é fechada (``grab_set`` +
    ``wait_window``); em seguida ``get_action`` informa se o botão principal
    foi clicado.

    Args:
        master: Widget pai (pode ser None, como no erro de boot em main.py).
        spec: Ícone, título e texto do botão do diálogo.
        message: Mensagem exibida no corpo da janela.
    """

    def __init__(self, master, spec: DialogSpec, message: str):
        super().__init__(master)
        self._spec = spec
        self._message = message
        self._action = False
        self._master = master
        self._setup_ui()
        self.update_idletasks()
        self.grab_set()
        self.wait_window()

    def _setup_ui(self):
        """Configura a janela, cria/posiciona os widgets base e os extras das subclasses."""
        self._configure_window()
        self._build_widgets()
        self._layout_widgets()
        
        # Widgets adicionais definidos pelas subclasses
        self._build_extended_widgets()
        self.layout_extended_widgets()
    
    def _configure_window(self):
        """Define título, tamanho e aparência da janela."""
        self.title(self._spec.header)
        self.geometry("360x240")
        self.resizable(False, False)
        self.configure(
            fg_color=COLORS.fundo_primario,
            border_width=1,
            border_color=COLORS.bordas
        )
        self.transient(self._master)

    def _build_extended_widgets(self):
        """Gancho para subclasses criarem widgets extras. Não faz nada na base."""
        pass

    def layout_extended_widgets(self):
        """Gancho para subclasses posicionarem widgets extras. Não faz nada na base."""
        pass

    def _on_click_button(self):
        """Registra a ação como confirmada e fecha a janela."""
        self._action = True
        self.destroy()

    def _build_widgets(self):
        """Cria ícone, título, mensagem e o botão principal."""
        self._icon = Image.open(self._spec.icon_path).convert("RGBA")
        self._icon_ctk = CTkImage(self._icon, size=(36,36))
        self._icon_label = CTkLabel(self, image=self._icon_ctk, text="")


        self._title_label = CTkLabel(
            self, 
            text=self._spec.header,
            text_color=COLORS.texto_principal,
            font=FONTS.titulo_tela,
            wraplength=300,
            justify="center"
            )

        self._detail_frame = CTkFrame(
            self,
            width=288,
            height=14,
            fg_color=COLORS.fundo_secundario,
            border_width=1,
            border_color=COLORS.bordas,
            corner_radius=6
        )

        self._detail_label = CTkLabel(
            self._detail_frame,
            width=288,
            height=14,
            text=self._message,
            text_color=COLORS.texto_secundario,
            font=FONTS.subtitulo_menor,
            wraplength=280,
            justify="center",
        )

        self._buttons_frame = CTkFrame(
            self,
            width=288,
            height=30,
            fg_color=COLORS.transparente,
            border_width=0,
        )

        self._button_action = CTkButton(
            self._buttons_frame,
            text=self._spec.button_text,
            width=90,
            height=28,
            corner_radius=5,
            border_width=1,
            border_color=COLORS.bordas,
            fg_color=COLORS.botao_principal,
            hover_color=COLORS.botao_selecionado,
            text_color=COLORS.texto_botao_principal,
            font=FONTS.botao_primario,
            command=self._on_click_button
        )

    def _layout_widgets(self):
        """Posiciona os widgets base na janela."""
        self._icon_label.pack(pady=(24, 8))
        self._title_label.pack(padx=24, pady=(0, 12))
        self._detail_frame.pack(padx=24, fill="x")
        self._detail_label.pack(padx=12, pady=10, fill="x")
        self._buttons_frame.pack(pady=(16, 20))
        self._button_action.pack(side="right", padx=(0, 8))
        
    def get_action(self):
        """
        Informa se o botão principal foi clicado.

        Returns:
            bool: True se o usuário clicou no botão principal; False se
            cancelou ou fechou a janela.
        """
        return self._action

class interactionWindowConfirm(InteractionWindow):
    """Diálogo de confirmação: adiciona o botão "Cancelar" ao lado de "Sim"."""

    def __init__(self, master, spec: DialogSpec, message: str):
        super().__init__(master, spec, message)

    def _on_click_button_cancel(self):
        """Registra a ação como cancelada e fecha a janela."""
        self._action = False
        self.destroy()

    def _build_extended_widgets(self):
        """Cria o botão "Cancelar"."""
        self._button_cancel = CTkButton(
            self._buttons_frame,
            text="Cancelar",
            width=69,
            height=28,
            corner_radius=5,
            border_width=1,
            border_color=COLORS.bordas,
            fg_color=COLORS.elevado,
            hover_color=COLORS.botao_selecionado,
            text_color=COLORS.texto_botao_principal,
            font=FONTS.botao_secundario,
            command=self._on_click_button_cancel
        )

    def layout_extended_widgets(self):
        """Posiciona "Sim" à direita e "Cancelar" à esquerda."""
        self._button_action.pack(side="right", padx=(0, 8))
        self._button_cancel.pack(side="left", padx=(0, 8))
        

class FactoryInteractionWindow:
    """
    Factory estática das janelas de interação.

    Todos os métodos bloqueiam até o usuário fechar a janela e retornam a
    instância já fechada, para consulta de ``get_action``.
    """

    @staticmethod
    def alert_window(master, message: str) -> InteractionWindow:
        """Exibe um alerta (ícone de triângulo, botão "Ok")."""
        return InteractionWindow(
            master=master, 
            spec=TYPES[DialogType.ALERT], 
            message=message)

    @staticmethod
    def error_window(master, message: str) -> InteractionWindow:
        """Exibe uma mensagem de erro (botão "Ok")."""
        return InteractionWindow(
            master=master,
            spec=TYPES[DialogType.ERROR],
            message=message
        )

    @staticmethod
    def confirm_window(master, message: str) -> interactionWindowConfirm:
        """Pede confirmação ("Sim"/"Cancelar"); use ``get_action`` para ler a escolha."""
        return interactionWindowConfirm(
            master=master,
            spec=TYPES[DialogType.CONFIRM],
            message=message
        )

    @staticmethod
    def success_window(master, message: str) -> InteractionWindow:
        """Exibe uma mensagem de sucesso (botão "Ok")."""
        return InteractionWindow(
            master=master,
            spec=TYPES[DialogType.SUCCESS],
            message=message
        )