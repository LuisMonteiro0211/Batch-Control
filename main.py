"""
Ponto de entrada da aplicação Batch-Control. Execute na raiz do repositório:

    python main.py

O diretório do script fica na frente do sys.path, por isso `import src.*`
funciona quando este arquivo está na raiz do projeto. A geração de
bytecode (``__pycache__``) é desativada antes dos imports do projeto.
"""

import sys
sys.dont_write_bytecode = True
from src.paths import get_path
from src.gui.app import BatchControlApp
from src.gui.splash_screen import SplashScreen
from src.gui.interaction_window import FactoryInteractionWindow

def main() -> None:
    """
    Exibe a splash de carregamento e, em seguida, a janela principal.

    Os caminhos são resolvidos por ``get_path`` antes da splash; um erro
    nesse ponto não é tratado e encerra o programa sem janela de erro.

    A SplashScreen executa o Loader. Se ele falhar com um BatchControlError,
    apenas uma janela de erro é exibida e a aplicação não é aberta; caso
    contrário, o AppContext carregado é entregue ao BatchControlApp.
    """

    batch_path = get_path()
    splash = SplashScreen(batch_control_paths=batch_path)
    splash.mainloop()

    splash_error = splash.get_error()

    if splash_error is not None:
        FactoryInteractionWindow.error_window(master=None, message=str(splash_error))

    else:
        app_context = splash.get_context()
        app = BatchControlApp(context=app_context)
        app.run()

if __name__ == "__main__":
    main()
