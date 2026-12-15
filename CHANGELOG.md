# Changelog

## Porte 1.4-port.1 — Linux e Windows

### Windows
- O mesmo código roda no Linux e no Windows; `tools/build_windows.py` gera o `.exe` e o GitHub Actions testa e
  compila a cada envio

### Linux
- `tools/build_appimage.py` gera o `The_Sims_4_Translator-x86_64.AppImage` (usa o `.desktop` e os ícones de
  `packaging/`); o GitHub Actions passou a compilar e testar o AppImage a cada envio e a publicá-lo na release

### Tradutores
- **DeepL foi descontinuado**: removido do seletor de tradutores, da tela de opções e das chamadas de tradução;
  quem já tinha uma chave do DeepL salva pode continuar usando Google, MyMemory ou um dos tradutores de IA
  (Gemini, OpenAI/compatível, Claude)

### Segurança das chaves de API
- As chaves de API (Gemini, OpenAI/compatível, Claude) não ficam mais em texto puro no `config.xml`:
  agora são criptografadas e guardadas à parte, em `<usuario>_Apikeys_Crypted.TS4CRYPT`, na mesma pasta de
  configurações; instalações antigas são migradas automaticamente (as chaves em texto puro são apagadas do
  `config.xml` assim que migram)
- A chave de criptografia é derivada do usuário do sistema e do nome do computador (sem senha pra digitar),
  então só esse usuário nesse computador consegue abrir o arquivo — inclusive o próprio programa
- Pra ver as chaves salvas (ex.: recuperar uma esquecida), use a ferramenta `Ts4Transcrypt`, incluída ao lado do
  programa: `Ts4transcrypt.bat -<arquivo.TS4CRYPT>` no Windows, `./ts4transcrypt.sh --<arquivo.TS4CRYPT>` no
  Linux (ou `python3 tools/ts4transcrypt.py <arquivo.TS4CRYPT>` rodando do código-fonte)
- Configuração e dicionários em `%APPDATA%\sims4-translator`; reaproveita `dictionary` e `prefs\config.xml`
  colocados ao lado do `.exe`
- Detecção da pasta do jogo (EA app/Origin e Steam), de "Documentos" (inclusive OneDrive) e do idioma do sistema
- Erros inesperados aparecem numa mensagem e vão para `error.log`

### Trazido da versão 1.4 do original
- Importar e exportar JSON e binário do Sims 4 Studio
- Exportar somente a seleção
- Tradutor MyMemory (sem chave)
- Idiomas de interface: francês, alemão, italiano, ucraniano, dinamarquês e indonésio; arquivos atualizados de
  chinês, polonês, russo e espanhol

### Mudanças de comportamento
- "Buscar e substituir" agora é texto simples por padrão; marque **Expressão regular** para usar padrões
- Ctrl+T com várias linhas selecionadas abre a tradução em lote

### Visual
- Botões, campos de texto, caixas de seleção, menus, abas, dica de contexto, barra de progresso e barra de
  rolagem agora têm cantos arredondados (claro e escuro)
- Novo tema "vidro líquido" em preto e branco: barra de menu, barra de ferramentas, cabeçalho da tabela e os
  campos/botões passam a usar branco ou preto translúcido sobre o fundo da janela (que continua opaco — o Qt não
  borra o papel de parede atrás), criando um efeito de painéis foscos empilhados; as cores de status das linhas
  (traduzido, validado, em andamento, não validado) e as cores de sintaxe do editor de texto foram mantidas como
  estavam
- `tools/rcc_pack.py`: troca um arquivo dentro de `resources/resource_rc.py` sem precisar do `pyside6-rcc`

### Correções: perda de dados
- "Sair" pelo menu fechava sem perguntar sobre alterações não salvas
- Abrir ou arrastar outro arquivo descartava o trabalho sem perguntar
- Finalizar pacote reescrevia o arquivo no lugar, apagava textos que só existiam na tradução e sobrescrevia o backup
- Gravações passaram a ser atômicas (arquivo temporário e troca)
- Com um pacote selecionado entre vários, validar tudo, redefinir, traduzir em lote e substituir alteravam também
  linhas de outros pacotes com a mesma instância
- "Salvar" e "Finalizar pacote" gravavam as strings de **todos** os pacotes abertos no arquivo do pacote
  selecionado (não só as dele) quando havia mais de um aberto com a mesma instância
- "Substituir tudo" criava um "desfazer" por linha; agora é um só
- Exportar binário com várias instâncias perdia tabelas; o nome do STBL usava a instância do idioma de origem
- Um dicionário corrompido impedia abrir qualquer arquivo; dicionários salvos só valiam após reiniciar

### Correções: tradução
- A tradução em lote não funcionava (métodos de cancelamento ausentes)
- Variáveis do jogo voltaram a ser protegidas no Google e no DeepL
- Resposta do Google sem resultado era gravada como se fosse a tradução
- Depois de parar um lote, as traduções seguintes continuavam "canceladas"
- Textos com mais de 1024 caracteres geravam um lote vazio
- Fechar a janela de tradução agora interrompe o lote

### Outras correções
- Troca de grupo (original / high-bit / low-bit) quebrava; atalhos com Ctrl eram detectados errado
- Expressão regular inválida, XML com BOM, chave de API só com números, pacotes "merged" e arquivos corrompidos

## Porte Linux 1.3-linux.2

Correções baseadas nas issues abertas do projeto original (voky1/sims4-translator).

- **Novos tradutores de IA** (issue #26): Gemini, OpenAI e compatíveis (ChatGPT, DeepSeek, Grok, Groq, OpenRouter,
  Ollama, LM Studio...) e Claude, em **Opções → Tradutores**; os marcadores `{0.SimFirstName}` etc. são preservados
- **Erro 429 / "Too many requests"** (#22, #29, #31, #33, #26): intervalo mínimo entre chamadas, no máximo 1–2 traduções em
  paralelo, novas tentativas com espera crescente (respeita `Retry-After`) e mensagem clara
- **Travamentos na tradução em lote** (#3, #6, #32): o botão "Parar" podia ficar preso para sempre e a janela
  congelava esperando as threads; agora o cancelamento não bloqueia, todo trabalho sempre termina e as chamadas de rede
  têm tempo limite
- **DeepL erro 400** (#23): códigos de idioma normalizados (`EN`→`EN-US`, `PT`→`PT-PT`, origem sem região) e a mensagem do
  DeepL agora aparece
- **Chinês** (#24): Google com `zh-CN`/`zh-TW` e DeepL com `ZH-HANS`/`ZH-HANT`
- **ProxyError "Unable to connect to proxy"** (#20): se o proxy do ambiente estiver quebrado, tenta sem proxy
- **Lote com número de linhas diferente**: em vez de perder o lote, traduz string por string
- **Sim / Não / Cancelar sem tradução** (#18): os textos do próprio Qt agora seguem o idioma da interface
- `prefs/dlc.ini` atualizado (EP21 / SP82)
- Testes novos para o tradutor (43 no total)

## Porte Linux 1.3-linux.1

Porte nativo para Linux do The Sims 4 Translator 1.3 RC (original: voky1).

- Removida a dependência do Windows (registro/`ctypes.windll`): o tema claro/escuro agora vem do Qt 6.5+ e,
  como alternativa, do GNOME (gsettings), KDE (kdeglobals) ou `GTK_THEME`
- Configuração e dicionários seguem o padrão XDG (`~/.config` e `~/.local/share`); modo portátil com um arquivo `portable`
- Arquivos de dados são lidos a partir da pasta do programa, e não mais da pasta atual (funciona de qualquer diretório)
- Área de transferência pelo Qt (removido o `pyperclip`, que exigia xclip/xsel/wl-clipboard)
- Corrigido o arrastar-e-soltar de arquivos (o caminho perdia a `/` inicial) e adicionado suporte a vários arquivos
- Abrir arquivos pela linha de comando: `sims4-translator mod.package`; opções `--help` e `--version`
- Detecção automática da pasta do jogo e da pasta de Mods (Steam/Proton, Flatpak, Lutris, Heroic, Wine)
- Busca dos arquivos do jogo sem diferenciar maiúsculas/minúsculas (o Linux diferencia)
- Comparação de caminhos na finalização não confunde mais `A.package` com `a.package`
- `prefs/dlc.ini` atualizado (agora até EP21 e SP82, lista do anadius)
- Pacotes novos (EP/GP/SP) que ainda não constam em `prefs/dlc.ini` passam a ser detectados pelas pastas do jogo
- Arquivos temporários únicos (antes colidiam em `/tmp` por nome); gravação atômica da configuração
- Tradutor online: HTTPS, tempo limite de 15 s, endpoint JSON do Google com fallback para o antigo, e erros de rede
  mostrados em vez de travar
- Novo idioma de interface: **Português (Brasil)**; idioma e destino padrão seguem o idioma do sistema
- Fontes alternativas para Linux (Noto Sans, DejaVu) e estilo Qt `windows`/`fusion` selecionável
- Testes automatizados (`tests/`) e `tools/rcc_extract.py` (extrai as fontes embutidas em `resource_rc.py`)

## Version 1.3 - 2024-07-09

- Added light and dark themes
- Added Polish language

## Version 1.2 - 2024-06-18

- Added a visual indicator of translation progress
- Fixed several bugs

## Version 1.2 RC - 2024-06-15

- Added the possibility of automatic translation
- Added DeepL support
- The translation files of this application are placed in separate files
- The Sims 4 language settings are placed in a separate file

## Version 1.1.2 - 2020-12-07

- Fixed translation using Google Translate
- Fixed a bug related to incorrect line selection when editing (Windows 7)
  
## Version 1.1 - 2020-11-18

- The list of extensions is made in a separate file, so that I don't have to upload a new version every time, and you download it (for those who use the dictionaries of the base game and extensions)
- Fixed crash with a large number of dictionaries
  
## Version 1.0.1 - 2020-09-24

- Fixed bug with access to settings
  
## Version 1.0 - 2020-09-24

- Added Chinese language
- Аdded 64-bit version (32-bit version will no longer be supported)
- A lot of fixes that are a bit lazy to list
  
## Version 1.0 RC - 2020-08-24

- Added support for STBL files
- Added support for exporting XML files for the Deaderpool's STBL editor
- Added the ability to insert new record
- Added the ability to set the high-bit for groups
- Added the ability to translate from dictionaries created for other mods
- Improved export
- Fixed an error when starting the program if there are non-Latin characters in the path
  
## Version 0.4 - 2020-07-10

- Added Google Translate
- Trying to get rid of virus warnings in Avast antivirus
  
## Version 0.3 - 2020-07-04

- Added support for import XML files created with Deaderpool's STBL editor
- Attempt to fix some problems in the interface
  
## Version 0.2 - 2020-07-02

- Added support for simplified Chinese (CHS_CN)
