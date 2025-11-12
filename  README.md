Gestão de Clientes & Pedidos (Tkinter + IA)

Um aplicativo de desktop simples para gerenciar clientes e seus pedidos, construído com Python, Tkinter e SQLite. Este projeto foi desenvolvido como parte de uma atividade de aprendizado, com foco na prototipação rápida de GUI, persistência de dados e uso responsável de IA para auxiliar no desenvolvimento.

O aplicativo utiliza o tema sv-ttk para uma aparência moderna (com suporte a modo claro e escuro) e tkcalendar para seleção de datas.

Funcionalidades

Gestão de Clentes: CRUD (Criar, Ler, Atualizar, Deletar) completo.

Busca Rápida: Filtra clientes por nome ou e-mail.

Criação de Pedidos: Permite selecionar um cliente, adicionar múltiplos itens (produto, qtd, preço) e calcula o total automaticamente.

Listagem de Pedidos: Visualiza todos os pedidos com filtro por intervalo de datas.

Exportação: Exporta os detalhes de um pedido selecionado para CSV ou PDF.

Interface Moderna: Permite alternar entre tema claro e escuro em tempo real.

UX Polida: Validações de formulário, feedback ao usuário, ícones e cores de botão para ações (Novo, Editar, Excluir).

Screenshots

(Sugestão: Tire screenshots do seu app e coloque aqui. Use as imagens que você me enviou!)

Tema Escuro (Dark)

Tema Claro (Light)

[Insira aqui seu screenshot do tema escuro]

[Insira aqui seu screenshot do tema claro]

Tecnologias Utilizadas

Python 3.10+

Tkinter (e ttk para widgets modernos)

SQLite3 (para persistência de dados local)

sv-ttk: Para aplicar os temas modernos (light/dark).

tkcalendar: Para os widgets de seleção de data (pop-up de calendário).

reportlab: Para a funcionalidade de exportação de pedidos em PDF.

Como Rodar

Clone o repositório:

git clone https://github.com/KelsonFelipe79/tk-clientes-pedidos
cd tk-clientes-pedidos


Crie e ative um ambiente virtual (venv):

# No Windows
python -m venv .venv
.\.venv\Scripts\activate

# No macOS / Linux
python3 -m venv .venv
source .venv/bin/activate


Instale as dependências:
O projeto usa algumas bibliotecas externas. Instale-as usando o requirements.txt.

pip install -r requirements.txt


Execute o aplicativo:

python main.py
