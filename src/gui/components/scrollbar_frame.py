"""
Módulo do frame base das tabelas (ProductTable e BatchTable).

Métodos públicos:
    - insert_frame_item(frame_item: CTkFrame): Insere uma linha (card) no frame.
    - clear_cards_itens(): Destrói todas as linhas inseridas.
    - message(message, icon): Exibe um label com mensagem informativa no centro do frame.
    - create_canvas(): Monta canvas, frame interno e rolagem pelo mouse.

Uso recomendado:
    >>> from src.gui.components.scrollbar_frame import ScrollbarFrame
    >>> scrollbar_frame = ScrollbarFrame(master)
    >>> scrollbar_frame.insert_frame_item(frame_item)

Observações:
    - As linhas são empilhadas com ``pack(side="top")`` diretamente no
      frame, na ordem de inserção.
    - ``create_canvas`` não é chamado em nenhum lugar do projeto; as tabelas
      atuais não usam o canvas nem a rolagem.
"""

from customtkinter import CTkFrame, CTkCanvas, CTkLabel, CTkImage
from src.gui.theme import COLORS, FONTS

class ScrollbarFrame(CTkFrame):
    """
    Frame com borda que serve de base para as tabelas da aplicação.

    Args:
        master: Widget pai do frame.
    """
    def __init__(self, master):
        super().__init__(master)
        self._configure_layout()
        self._cards_itens = []
        self._message: bool = False

    def _configure_layout(self):
        """Define dimensões, borda e fundo do frame externo."""
        self.configure(
            width=681,
            height=200,
            fg_color=COLORS.transparente,
            corner_radius=5,
            border_width=1,
            border_color=COLORS.bordas,
        )

    def _create_canvas(self) -> CTkCanvas:
        """Cria e retorna o canvas (o retorno não é guardado em ``self._canvas``)."""
        return CTkCanvas(
            self,
            width=681,
            height=168,
            highlightthickness=0,
            background=COLORS.transparente,
        )

    def _create_frame_to_canvas(self):
        """Cria o frame interno que ficaria dentro do canvas."""
        self._frame_to_canvas = CTkFrame(
            self._canvas,
            fg_color=COLORS.transparente)

    def _create_window_to_canvas(self):
        """Coloca o frame interno no canvas e observa mudanças de tamanho."""
        self._window_to_canvas = self._canvas.create_window(
            (0, 0),
            window=self._frame_to_canvas,
            anchor="nw",
            tags="frame_to_canvas",
            width=681,
        )
        self._frame_to_canvas.bind("<Configure>", self._on_frame_to_canvas_configure)

    def _on_frame_to_canvas_configure(self, event):
        """Atualiza a área rolável e a largura do frame interno quando ele muda de tamanho."""
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        self._canvas.itemconfig("frame_to_canvas", width=event.width)

    def _bind_mouse_wheel(self):
        """Vincula a roda do mouse à rolagem do canvas (em toda a aplicação, via ``bind_all``)."""
        self._canvas.bind_all("<MouseWheel>", self._on_mouse_wheel)

    def _on_mouse_wheel(self, event):
        """Rola o canvas conforme o ``delta`` do evento da roda do mouse."""
        self._canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def _configure_scrollbar(self):
        """Revincula o ``<Configure>`` do frame interno (mesmo bind de ``_create_window_to_canvas``)."""
        self._frame_to_canvas.bind("<Configure>", self._on_frame_to_canvas_configure)
    
    # Métodos públicos
    def insert_frame_item(self, frame_item: CTkFrame):
        """
        Insere uma linha na tabela e guarda a referência para limpeza posterior.

        Args:
            frame_item: Frame da linha a ser exibida.
        """
        self._cards_itens.append(frame_item) # Persiste o estado dos cards
        frame_item.pack(side="top", fill="x")
        frame_item.pack_propagate(False)

    def clear_cards_itens(self) -> None:
        """Destrói todas as linhas inseridas e esvazia a lista interna."""
        if len(self._cards_itens) > 0:
            for card_item in self._cards_itens:
                card_item.destroy()
            self._cards_itens = []

    def message(self, message: str, icon: CTkImage):
        """
        Exibe um label com mensagem informativa no centro do frame.

        Args:
            message: Texto exibido.
            icon: Ícone exibido à esquerda do texto.
        """
        self._message_label = CTkLabel(
            self,
            image=icon,
            compound="left",
            text=message,
            text_color=COLORS.texto_principal,
            font=FONTS.subtitulo_tela,
            anchor="center",
        )
        self._message_label.place(x=266, y=92)
        self._message = True

    def _destroy_message_label(self) -> None:
        """Remove da tela o label de mensagem exibido por message()."""
        self._message_label.destroy()   
        
    def create_canvas(self):
        """Monta canvas, frame interno e rolagem pelo mouse. Atualmente não é usado."""
        self._create_canvas()
        self._create_frame_to_canvas()
        self._create_window_to_canvas()
        self._bind_mouse_wheel()
        self._configure_scrollbar()

    def _get_message_status(self) -> bool:
        """Retorna True se há um label de mensagem exibido."""
        return self._message
    
    def _set_message_status(self, status: bool) -> None:
        """Atualiza o indicador de label de mensagem exibido."""
        self._message = status