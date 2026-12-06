"""
Módulo da factory de campos de entrada estilizados com o tema.

Métodos públicos (todos estáticos):
    - create_entry(): Campo de texto livre.
    - create_number_entry(): Campo que aceita só dígitos (com limite opcional).
    - create_data_entry(): Campo numérico que formata a data como DD/MM/AAAA.
    - create_locked_entry(): Campo somente leitura.
    - create_search_entry(): Campo de busca com debounce.
    - create_segmented_button(): Seletor entre opções (ex.: Ativo/Inativo).
    - set_value_entry() / set_value_locked_entry(): Preenchem campos.

Uso recomendado:
    >>> from src.gui.components.factory import FieldFactory
    >>> entry = FieldFactory.create_entry(master, placeholder="Nome do produto")
    >>> data_entry = FieldFactory.create_data_entry(master, placeholder="Data de validade")
    >>> entry.field.pack(pady=20)
    >>> data_entry.field.pack(pady=20)
"""

from typing import Any, Callable, List, Optional
from customtkinter import CTkEntry, CTkSegmentedButton
from src.gui.theme import COLORS, FONTS
from .form_field import FormField
from src.dtos.product_dto import ProductCardDTO, SearchObjectTransfer
from src.interface.protocols import SearchProductByNameProtocol
from src.exceptions.exceptions import NoSearchValueError


class FieldFactory:
    """Factory estática de campos de entrada com o estilo padrão da aplicação."""
    @staticmethod
    def create_entry(master, placeholder, width=159, height=27) -> FormField:
        """
        Cria um campo de entrada de texto livre.

        Args:
            master: Widget pai do campo de entrada.
            placeholder: Texto de placeholder do campo de entrada.
            width: Largura do campo de entrada.
            height: Altura do campo de entrada.

        Returns:
            FormField: Campo de entrada de texto encapsulado.
        """
        entry = CTkEntry(master=master, placeholder_text=placeholder)
        entry.configure(
            width=width,
            height=height,
            corner_radius=5,
            fg_color=COLORS.elevado,
            border_width=1,
            border_color=COLORS.bordas,
            text_color=COLORS.desabilitado,
            font=FONTS.subtitulo_menor,
        )
        return FormField(field=entry)

    @staticmethod
    def set_value_entry(entry: CTkEntry, value: Any):
        """
        Substitui o conteúdo de um campo de entrada editável.

        Args:
            entry: Campo de entrada de texto.
            value: Novo valor do campo.
        """
        entry.delete(0, "end")
        entry.insert(0, value)
    
    @staticmethod
    def create_number_entry(
        master,
        placeholder,
        width=159,
        height=27,
        max_digits: Optional[int] = None,
    ) -> FormField:
        """
        Cria um campo que aceita apenas dígitos (sem sinal nem separador decimal).

        A validação é feita a cada tecla (``validate="key"``); o texto do
        placeholder é sempre aceito.

        Args:
            master: Widget pai do campo de entrada.
            placeholder: Texto de placeholder do campo de entrada.
            width: Largura do campo de entrada.
            height: Altura do campo de entrada.
            max_digits: Limite máximo de dígitos (opcional).

        Returns:
            FormField: Campo de entrada de número encapsulado.
        """
        number_entry = CTkEntry(master=master, placeholder_text=placeholder)
        number_entry.configure(
            width=width,
            height=height,
            corner_radius=5,
            fg_color=COLORS.elevado,
            border_width=1,
            border_color=COLORS.bordas,
            text_color=COLORS.desabilitado,
            font=FONTS.subtitulo_menor,
        )

        def _just_number(novo_valor):
            """
            Valida o valor que o campo terá após a tecla digitada.

            Args:
                novo_valor: Conteúdo proposto para o campo (``%P`` do Tk).

            Returns:
                True se o valor contém só dígitos (e respeita ``max_digits``), False caso contrário.
            """

            if novo_valor == placeholder:
                return True

            apenas_numeros = "".join(filter(str.isdigit, novo_valor))
            if novo_valor != apenas_numeros:
                return False
            if max_digits is not None:
                return len(apenas_numeros) <= max_digits
            return True

        validar = master.register(_just_number)
        number_entry.configure(
            validate="key",
            validatecommand=(validar, "%P"),
        )

        return FormField(field=number_entry)

    @staticmethod
    def create_data_entry(master, placeholder, width=159, height=27) -> FormField:
        """
        Cria um campo de data que insere as barras automaticamente (DD/MM/AAAA).

        Baseia-se em ``create_number_entry`` com no máximo 8 dígitos e
        reformata o texto a cada ``<KeyRelease>``.

        Args:
            master: Widget pai do campo de entrada.
            placeholder: Texto de placeholder do campo de entrada.
            width: Largura do campo de entrada.
            height: Altura do campo de entrada.

        Returns:
            FormField: Campo de entrada de data encapsulado.
        """
        form_field = FieldFactory.create_number_entry(
            master, placeholder, width, height, max_digits=8
        )
        date_entry = form_field.field

        def _format_data(event):
            """Reescreve o texto do campo inserindo as barras da data."""
            if event.keysym in ("BackSpace", "Delete", "Left", "Right", "Tab"):
                return

            date_number = "".join(filter(str.isdigit, date_entry.get()))

            if isinstance(date_entry, CTkEntry):
                new_date = date_number
                if len(date_number) > 4:
                    new_date = date_number[:2] + "/" + date_number[2:4] + "/" + date_number[4:]
                elif len(date_number) > 2:
                    new_date = date_number[:2] + "/" + date_number[2:]

                if date_entry.get() != new_date:
                    date_entry.delete(0, "end")
                    date_entry.insert(0, new_date)

        date_entry.bind("<KeyRelease>", _format_data)

        return form_field

    @staticmethod
    def create_locked_entry(master, width=159, height=27, value: Optional[str] = None) -> CTkEntry:
        """
        Cria um campo de entrada somente leitura.

        O campo só é desabilitado quando ``value`` é informado; com
        ``value=None`` ele continua editável até ``set_value_locked_entry``
        ser chamado.

        Args:
            master: Widget pai do campo de entrada.
            width: Largura do campo de entrada.
            height: Altura do campo de entrada.
            value: Valor inicial do campo.

        Returns:
            CTkEntry: Campo de entrada bloqueado.

        Exemplo de uso:
            >>> entry = FieldFactory.create_locked_entry(master, width=159, height=27, value="Fabricante...")
            >>> entry.pack(pady=20)
        """
        # Retorna CTkEntry, e não FormField, pois o usuário não digita neste campo.

        entry = CTkEntry(
            master=master,
            width=width,
            height=height,
            corner_radius=5,
            fg_color=COLORS.elevado,
            border_width=1,
            border_color=COLORS.bordas,
            text_color=COLORS.desabilitado,
            font=FONTS.subtitulo_menor,
        )

        if value is not None:
            entry.insert(0, value)
            entry.configure(state="disabled")
        return entry

    @staticmethod
    def set_value_locked_entry(entry: CTkEntry, value: Any):
        """
        Substitui o valor de um campo bloqueado, desbloqueando-o temporariamente.

        Args:
            entry: Campo de entrada bloqueado.
            value: Novo valor do campo.
        """
        entry.configure(state="normal")
        entry.delete(0, "end")
        entry.insert(0, value)
        entry.configure(state="disabled")

    @staticmethod
    def create_search_entry(
        master,
        placeholder,
        search_fn: Optional[SearchProductByNameProtocol] = None,
        trigger_controller: Optional[Callable] = None,
        width=159,
        height=27,
    ) -> FormField:
        """
        Cria um campo de busca com debounce de 300 ms ao digitar.

        A busca só é disparada quando o texto tem 2 ou mais caracteres e só
        acontece se ``search_fn`` e ``trigger_controller`` forem informados.
        O resultado é enviado ao ``trigger_controller`` em um
        SearchObjectTransfer. Ao apagar todo o texto com BackSpace, o
        ``trigger_controller`` recebe um SearchObjectTransfer com ambos os
        campos None (uma única vez até a próxima busca).

        Args:
            master: Widget pai do campo.
            placeholder: Texto de placeholder.
            search_fn: Função de busca por nome de produto.
            trigger_controller: Callback que recebe o SearchObjectTransfer.
            width: Largura do campo.
            height: Altura do campo.

        Returns:
            FormField: Campo de busca encapsulado.
        """
        search_entry = CTkEntry(master=master, placeholder_text=placeholder)
        search_entry.configure(
            width=width,
            height=height,
            corner_radius=5,
            fg_color=COLORS.elevado,
            border_width=1,
            border_color=COLORS.bordas,
            text_color=COLORS.desabilitado,
            font=FONTS.subtitulo_menor,
        )

        after_id = None # Fica fora das funções internas para persistir entre os eventos
        empty_search_notified = False

        def _search(text: str)-> None:
            """
            Executa a busca e envia o resultado ao ``trigger_controller``.

            Args:
                text: Texto digitado no campo de busca.
            """

            nonlocal empty_search_notified

            if search_fn is not None and trigger_controller is not None:
                empty_search_notified = False
                search_values = search_fn(name_product=text)
                search_object = SearchObjectTransfer(
                    product_cards=search_values,
                    text_search=text
                )
                trigger_controller(search_object)
                


        def debounce_search(event):
            """
            Trata cada tecla: cancela a busca agendada e agenda uma nova em 300 ms.

            Args:
                event: Evento de teclado (``<KeyRelease>``).
            """
            # nonlocal permite reatribuir as variáveis definidas em create_search_entry
            nonlocal after_id
            nonlocal empty_search_notified


            if event.keysym in ("Left", "Right", "Tab", "Up", "Down"):
                return
            
            search_entry_value = search_entry.get().strip()

            if after_id is not None:
                search_entry.after_cancel(after_id) #Cancela o evento de busca anterior

            if event.keysym == "BackSpace" and search_entry_value == "" and not empty_search_notified:
                # Campo esvaziado: avisa o controller para voltar à lista de estoque baixo.
                empty_search_notified = True
                if trigger_controller is not None:
                    search_value = SearchObjectTransfer(
                        product_cards=None,
                        text_search=None
                    )
                    trigger_controller(search_value)
                    return

            if len(search_entry_value) < 2:
                return #Valor muito curto para pesquisa

            after_id = search_entry.after(300, lambda: _search(search_entry_value))
            

        search_entry.bind("<KeyRelease>", debounce_search)


        return FormField(field=search_entry)


    @staticmethod
    def create_segmented_button(master, list_buttons: List[str], width: int, height: int) -> FormField:
        """
        Cria um botão segmentado para seleção entre opções (ex: Ativo/Inativo).

        Args:
            master: Widget pai.
            list_buttons: Lista de opções exibidas no segmento.
            width: Largura do widget.
            height: Altura do widget.

        Returns:
            FormField: Botão segmentado encapsulado.
        """
        segmented_button = CTkSegmentedButton(
            master=master,
            values=list_buttons,
            width=width,
            height=height,
            corner_radius=5,
            fg_color=COLORS.elevado,
            text_color=COLORS.texto_botao_principal,
            font=FONTS.subtitulo_menor,

        )
        return FormField(field=segmented_button)