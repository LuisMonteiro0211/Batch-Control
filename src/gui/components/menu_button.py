"""
Módulo dos botões do menu lateral (sidebar).

Cada botão tem texto, ícone habilitado/desabilitado e efeito de hover
(eventos ``<Enter>``/``<Leave>``) enquanto não está selecionado.

Métodos públicos:
    - select(): Muda o estado do botão para selecionado.
    - deselect(): Muda o estado do botão para não selecionado.

Uso recomendado:
    >>> from src.gui.components.menu_button import MenuButton
    >>> btn = MenuButton(master, text="Produtos", name_icon="produtos", command=callback)
    >>> btn.pack(pady=20)
    >>> btn.select()
    >>> btn.deselect()
"""

from customtkinter import CTkButton
from src.gui.theme import COLORS, FONTS
from src.helpers.image_helper import icon_button
from typing import Callable

class MenuButton(CTkButton):
    """
    Botão do menu lateral com estados selecionado/não selecionado.

    Args:
        master: Widget pai do botão.
        text: Texto do botão.
        name_icon: Prefixo do ícone em ``src/icons``; são carregados
            ``<name_icon>_habilitado.png`` e ``<name_icon>_desabilitado.png``.
        command: Função a ser executada quando o botão for clicado.
    """

    def __init__(self, master, text: str, name_icon: str, command: Callable|None):
        self._is_selected = False
        self._icon_enabled = icon_button(name_icon + "_habilitado.png", size=(16, 16))
        self._icon_disabled = icon_button(name_icon + "_desabilitado.png", size=(16, 16))

        super().__init__(
            master=master,
            text=text,
            command=command,
            fg_color=COLORS.transparente,
            text_color=COLORS.desabilitado,
            font=FONTS.valor,
            image=self._icon_disabled,
            compound="left",
            anchor="w",
            hover=False,
            height=30,
            width=165,
            corner_radius=10
        )

        self.bind("<Enter>", self._on_mouse_enter)
        self.bind("<Leave>", self._on_mouse_leave)

    def _on_mouse_enter(self, event):
        """Destaca o fundo do botão quando o mouse entra (se não estiver selecionado)."""
        if not self._is_selected:
            self.configure(
                fg_color=COLORS.elevado,
                text_color=COLORS.desabilitado
            )

    def _on_mouse_leave(self, event):
        """Restaura o fundo transparente quando o mouse sai (se não estiver selecionado)."""
        if not self._is_selected:
            self.configure(
                fg_color=COLORS.transparente,
                text_color=COLORS.desabilitado
            )

    def select(self):
        """Marca o botão como selecionado e troca para o ícone habilitado."""

        self._is_selected = True

        self.configure(
            image=self._icon_enabled,
            fg_color=COLORS.botao_selecionado,
            text_color=COLORS.texto_selecionado
        )

    def deselect(self):
        """Marca o botão como não selecionado e volta ao ícone desabilitado."""

        self._is_selected = False
        self.configure(
            image=self._icon_disabled,
            fg_color=COLORS.transparente,
            text_color=COLORS.desabilitado
        )