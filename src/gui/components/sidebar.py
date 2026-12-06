"""
Módulo da sidebar (menu lateral) do aplicativo.

Mostra o título "BranchCtrl" e os botões de navegação "Produtos" e "Lotes".

Métodos públicos:
    - handler_click_product(): Callback para lidar com o clique no botão de produtos.
    - handler_click_batch(): Callback para lidar com o clique no botão de lotes.

Uso recomendado:
    >>> from src.gui.components.sidebar import Sidebar
    >>> sidebar = Sidebar(parent, on_click_product=lambda: print("Produtos"), on_click_batch=lambda: print("Lotes"))
    >>> sidebar.pack(side="left", fill="y")
    >>> sidebar.pack_propagate(False)

    >>> sidebar.handler_click_product()
    >>> sidebar.handler_click_batch()
"""



from customtkinter import CTkFrame, CTkLabel
from .menu_button import MenuButton
from src.gui.theme import COLORS, FONTS
from typing import Callable

class Sidebar(CTkFrame):
    """
    Menu lateral com os botões de navegação.

    Args:
        parent: Widget pai da sidebar.
        on_click_product: Função a ser executada quando o botão de produtos for clicado.
        on_click_batch: Função a ser executada quando o botão de lotes for clicado.
    """
    def __init__(self, parent, on_click_product: Callable, on_click_batch: Callable):
        self._on_click_product = on_click_product
        self._on_click_batch = on_click_batch

        super().__init__(parent)
        self._configure_layout()
        self._build_widgets()
        self._layout_widgets()

    def _configure_layout(self):
        """Define dimensões e cantos da sidebar."""
        self.configure(
            width=190,
            height=580,
            corner_radius=0,
        )

    def _build_widgets(self):
        """Cria título, subtítulo, separador e botões de menu."""
        # Título da sidebar
        self._title_sidebar = CTkLabel(self, 
        text="BranchCtrl",
        text_color=COLORS.texto_principal,
        font=FONTS.titulo_tela)

        # Subtítulo da sidebar
        self._subtitle_sidebar = CTkLabel(self,
        text="Controle de Lote",
        text_color=COLORS.desabilitado,
        font=FONTS.valor)

        # Linha separadora
        self._separator_sidebar = CTkFrame(self,
        width=165,
        height=2,
        fg_color=COLORS.bordas)

        self._label_cadastro = CTkLabel(self,
        text="CADASTRO",
        text_color=COLORS.desabilitado,
        font=FONTS.valor)

        # Botões da sidebar
        self._product_button = MenuButton(self, "Produtos", "produtos", command=self.handler_click_product)
        self._batch_button = MenuButton(self, "Lotes", "lotes", command=self.handler_click_batch)

    def _layout_widgets(self):
        """Posiciona os widgets com coordenadas fixas."""
        self._title_sidebar.place(x=14, y=8, anchor="nw")
        self._title_sidebar.pack_propagate(False)

        self._subtitle_sidebar.place(x=14, y=30, anchor="nw")
        self._subtitle_sidebar.pack_propagate(False)

        self._separator_sidebar.place(x=6, y=55, anchor="nw")
        self._separator_sidebar.pack_propagate(False)
        
        self._label_cadastro.place(x=14, y=74, anchor="w")
        self._label_cadastro.pack_propagate(False)

        self._product_button.place(x=6, y=105, anchor="w")
        self._product_button.pack_propagate(False)

        self._batch_button.place(x=6, y=135, anchor="w")
        self._batch_button.pack_propagate(False)

    def handler_click_product(self):
        """Seleciona "Produtos", desmarca "Lotes" e chama o callback de produtos."""
        self._product_button.select()
        self._batch_button.deselect()
        self._on_click_product()

    def handler_click_batch(self):
        """Seleciona "Lotes", desmarca "Produtos" e chama o callback de lotes."""
        self._product_button.deselect()
        self._batch_button.select()
        self._on_click_batch()