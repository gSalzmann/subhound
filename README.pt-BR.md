<p align="center">
  <a href="README.md">English</a> · <b>Português (Brasil)</b>
</p>

<p align="center">
  <img src="docs/img/banner.pt-BR.svg" alt="Subhound — um cão farejador que encontra a legenda certa para os seus vídeos" width="900">
</p>

<p align="center">
  <b>Aponte para uma pasta de filmes e séries: ele busca em cinco provedores de legendas ao mesmo tempo e mostra qual legenda serve para cada arquivo.</b><br>
  Uma janela de verdade, não um terminal. Sem instalador, sem Python — um único <code>.exe</code> de ~12 MB.
</p>

<p align="center">
  <a href="https://github.com/gSalzmann/subhound/releases/latest/download/Subhound.exe"><img alt="Baixar Subhound.exe" src="https://img.shields.io/badge/Baixar-Subhound.exe-FF9F1C?style=for-the-badge&logo=windows&logoColor=white"></a>
  <br><sub>Windows 10/11 x64 · <a href="https://github.com/gSalzmann/subhound/releases/latest">notas da versão</a> · compilado a partir do código pelo <a href="https://github.com/gSalzmann/subhound/actions/workflows/build.yml">GitHub Actions</a></sub>
</p>

<p align="center">
  <img alt="Windows 10/11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?logo=windows&logoColor=white">
  <img alt="Portátil" src="https://img.shields.io/badge/port%C3%A1til-sem%20instala%C3%A7%C3%A3o-2EA043">
  <img alt="5 provedores" src="https://img.shields.io/badge/provedores-5-FF9F1C">
  <img alt="Português e inglês" src="https://img.shields.io/badge/interface-Portugu%C3%AAs%20%7C%20English-8957E5">
  <img alt="Python + WebView2" src="https://img.shields.io/badge/Python-pywebview%20%2B%20WebView2-3776AB?logo=python&logoColor=white">
  <a href="LICENSE"><img alt="Licença MIT" src="https://img.shields.io/badge/licen%C3%A7a-MIT-8B949E"></a>
</p>

---

## Por que "Subhound"?

**Sub** vem de *subtitles*, "legendas" em inglês. **Hound** é o cão farejador — aquele que põe o focinho no
chão e segue um rastro até achar o que foi buscar.

É o que o programa faz: você entrega um arquivo de vídeo, ele pega o rastro (o nome do arquivo e a
"impressão digital" dele) e segue por cinco sites de legendas até achar a legenda feita para aquele arquivo.
No logotipo, o cão está com o focinho numa linha de legenda, e cada cor do rastro é um dos provedores
consultados.

## O que ele faz

- 📁 **Trabalha com a pasta inteira**: lista todos os vídeos (com as subpastas) e mostra quais ainda estão sem legenda
- 🐕 **Cinco provedores numa busca só**: OpenSubtitles, SubDL, SubSource, Legendas.net e Gestdown
- 🎯 **Diz qual legenda serve**: *feita para este arquivo*, *nome igual ao do vídeo* ou uma porcentagem de semelhança
- ⚡ **Resultados conforme chegam**: as legendas de cada provedor aparecem assim que ele responde; ninguém espera o mais lento
- 🏷️ **Filtro por provedor**: uma aba colorida para cada um, com a contagem — inclusive os que não acharam nada
- ⬇️ **Um clique para baixar**: a legenda é salva ao lado do vídeo, já com o nome certo
- 🎞️ **Legendas embutidas**: mostra as legendas que já vêm dentro do vídeo, em qualquer idioma, e extrai a que você escolher para um arquivo à parte
- ⏱️ **Ajuste de sincronia**: adianta ou atrasa a legenda e converte entre 23,976, 24 e 25 fps, com prévia e desfazer
- 🔤 **Acentos certos**: as legendas são salvas em UTF-8, e as antigas, em Windows-1252, são convertidas
- 🧺 **Em lote**: *Buscar para todos* e *Baixar melhores* para todos os vídeos sem legenda
- 📦 **Abre os pacotes para você**: temporadas em `.zip` ou `.rar` são extraídas e o episódio certo é escolhido
- 🖼️ **Pôsteres e títulos**: identifica o filme ou a série e mostra a capa
- 🌍 **Legendas em oito idiomas**: português (Brasil e Portugal), inglês, espanhol, francês, italiano, alemão e japonês — ou português e inglês juntos
- 🎨 **Temas escuro e claro**, com oito cores de destaque
- 🔑 **Suas contas, suas cotas**: o limite de download de cada provedor fica sempre à vista, e o provedor cuja cota do dia acabou é pulado
- 💾 **Portátil**: um `.exe`, nada para instalar; se quiser, guarda as configurações ao lado do `.exe`
- 🌐 **Português e inglês**: segue o idioma de exibição do Windows automaticamente
- 🔔 **Aviso de versão nova**: ao abrir, confere no GitHub se saiu uma versão nova (dá para desligar)

## Capturas de tela

<img src="docs/img/window.pt-BR.png" alt="Janela do Subhound: a lista de vídeos à esquerda e, para o filme selecionado, as legendas encontradas em cada provedor" width="900">

À esquerda, os vídeos da pasta; à direita, todas as legendas encontradas para o vídeo selecionado, da que
mais combina para a que menos combina. As abas coloridas filtram por provedor.

### O quanto a legenda combina

Todo resultado traz uma de três marcas:

| Marca | Significado |
|---|---|
| 🟢 **Feita para este arquivo** | O provedor reconhece o arquivo exato pela impressão digital dele (hash). A sincronia é garantida. Só o OpenSubtitles faz isso. |
| 🔵 **Nome igual ao do vídeo** | O nome da versão da legenda é idêntico ao do arquivo. Quase sempre fica em sincronia. |
| 🟡 **Anel com porcentagem** | Mesmo filme ou episódio, outra versão. Quanto maior a semelhança, maior a chance; pode ficar fora de sincronia. |

O primeiro resultado também vem marcado como **recomendado**. As outras etiquetas mostram o provedor, quem
enviou, o número de downloads, *enviador confiável*, *para surdos*, *tradução automática* e *pacote da
temporada*.

### Séries

<img src="docs/img/series.pt-BR.png" alt="Um episódio de série com legendas de cinco provedores; dois episódios já baixados" width="900">

Os episódios são reconhecidos pelo nome do arquivo (`S01E02`, `1x02`…). Os vídeos baixados ganham a marca
**Baixada**, e as abas *Sem legenda* e *Com legenda* atualizam as contagens na hora.

### Resultados conforme chegam

<img src="docs/img/progressive.pt-BR.png" alt="Uma busca em andamento: três provedores já responderam e dois ainda estão girando" width="900">

Os provedores são consultados em paralelo. Os que já responderam mostram a contagem; os que ainda estão
trabalhando mostram um indicador girando. A janela nunca trava durante a busca.

### Provedor que não achou nada

<img src="docs/img/provider-empty.pt-BR.png" alt="A aba do Gestdown com 0 resultados e o motivo: ele só tem legendas de séries" width="900">

O provedor sem resultados continua na barra, com **0**. Clique nele e o Subhound explica o motivo — por
exemplo, o Gestdown só tem séries e o Legendas.net só tem português.

### Busca e download em lote

<img src="docs/img/batch.pt-BR.png" alt="Busca em lote em andamento, com a barra de progresso no rodapé da lista" width="900">

**Buscar para todos** busca legendas para todos os vídeos da lista. **Baixar melhores** baixa a melhor
legenda de cada vídeo sem legenda, depois de pedir confirmação. Se a cota diária de um provedor acabar no
meio, os vídeos seguintes recebem a melhor legenda dos outros provedores.

### Legendas que já estão no vídeo

<img src="docs/img/embedded.pt-BR.png" alt="A aba Arquivo original: as cinco legendas embutidas num episódio, com o botão Extrair em cada uma" width="900">

Muitos vídeos já trazem legendas dentro do próprio arquivo. A aba **Arquivo original** lista todas elas, de
qualquer idioma, com o formato, o nome da faixa e as marcações (padrão, forçada, para surdos). **Extrair**
salva a legenda escolhida como `.srt` ao lado do vídeo, seja qual for o formato dela dentro do arquivo, sem
usar a internet nem a cota de nenhum provedor.

| Legenda embutida | O que o Subhound faz |
|---|---|
| **SRT** e texto de MP4 (*tx3g*) | Extrai como `.srt` |
| **ASS / SSA** e **WebVTT** | Converte para `.srt`, que TVs e players simples leem; **manter .ass** (ou `.vtt`) salva no formato original, com os estilos |
| **PGS** (Blu-ray), **VobSub** (DVD) e outras em imagem | Aparecem na lista, mas não são texto: não dá para salvá-las como arquivo de legenda |

- A legenda embutida **no idioma da busca** vai para o topo da lista: ela foi feita para aquele arquivo, então a
  sincronia é garantida. As de outros idiomas ficam no fim da lista *Todos* e todas aparecem na aba
  *Arquivo original*.
- O **nome do arquivo** segue as opções de *Download*, como nas legendas baixadas: `Filme.srt` ou
  `Filme.en.srt`, mantendo ou substituindo a legenda que já existir.
- São lidos arquivos **MKV, WebM, MP4, M4V e MOV**. Na maioria dos MKV a extração leva um instante; quando o
  arquivo não tem índice das legendas, o vídeo inteiro é lido e o botão mostra a porcentagem.
- **Baixar melhores** não extrai legendas embutidas: essa é sempre uma escolha sua, vídeo a vídeo.

### Ajustar a sincronia

Quando a legenda está certa mas aparece adiantada ou atrasada, clique em **Ajustar sincronia**, ao lado do
nome do vídeo (o botão aparece quando já há uma legenda ao lado dele):

- **Adiantar ou atrasar**: em segundos, com os botões **−** e **+** de meio em meio segundo. Positivo faz a
  legenda aparecer depois; negativo, antes.
- **Taxa de quadros**: para a legenda que começa certa e vai saindo de sincronia ao longo do filme — ela foi
  feita para outra versão do vídeo. Converte entre **23,976**, **24** e **25 fps**.
- Antes de aplicar, a janela mostra quando a primeira fala vai começar. Depois de aplicar, confira no player
  e ajuste de novo se precisar; **Desfazer ajustes** devolve o arquivo exatamente como ele era, enquanto o
  Subhound estiver aberto.
- Funciona em `.srt`, `.vtt`, `.ass` e `.ssa`. O arquivo é alterado no lugar, mantendo o nome.

### Acentos e codificação

Muitas legendas em português ainda circulam em **Windows-1252**, a codificação antiga do Windows, e muitas TVs
e players leem tudo como UTF-8 — aí aparece `Ã§` no lugar de `ç`. Com **Salvar em UTF-8** (ligado por
padrão, em *Configurações → Download*), toda legenda baixada ou extraída é gravada em **UTF-8 com BOM**, que
TVs e players reconhecem. As de japonês em Shift-JIS também são convertidas. O aviso do download diz quando
houve conversão.

### Limites de download

<img src="docs/img/limits.pt-BR.png" alt="O painel de limites de download aberto: saldo, limite e hora da renovação de cada provedor" width="900">

A barra superior mostra uma pastilha por provedor ligado, com o que ele ainda deixa baixar hoje. Clique nela
para abrir o painel com o limite, a hora da renovação e as observações de cada um. O saldo é atualizado a
cada download, fica guardado entre uma abertura e outra e fica vermelho quando está acabando.

| Provedor | O que aparece |
|---|---|
| **OpenSubtitles** | Saldo, limite e hora da renovação. Sem usuário e senha o serviço só informa o saldo na resposta de um download: até o primeiro, a pastilha mostra **?** |
| **SubDL** | Uma estimativa, marcada com **~**, e a hora da renovação. O SubDL só informa a cota quando ela acaba: aí aparecem o limite e a renovação exatos |
| **SubSource** | O limite da chave gratuita: 7.200 requisições por dia, somando buscas e downloads. O saldo não é acompanhado |
| **Legendas.net** | Uma estimativa, marcada com **~**: o site não informa o saldo, então o Subhound conta os downloads que ele mesmo fez no dia |
| **Gestdown** | **∞** — não tem limite diário |

### Configurações

| Provedores | Aparência |
|:---:|:---:|
| <img src="docs/img/settings-providers.pt-BR.png" alt="Configurações dos provedores: chave liga/desliga, chave de API, testar conexão" width="440"> | <img src="docs/img/settings-appearance.pt-BR.png" alt="Configurações de aparência: tema, cor de destaque, pôsteres" width="440"> |

### Tema claro

<img src="docs/img/light.pt-BR.png" alt="Tema claro com a cor de destaque azul" width="900">

> As capturas são a interface real exibida com dados de exemplo (obras em domínio público e Creative
> Commons), por isso nenhuma conta ou biblioteca de verdade aparece nelas.

## Provedores

| Provedor | O que precisa | Vale saber |
|---|---|---|
| [**OpenSubtitles**](https://www.opensubtitles.com) | Chave de API ([gerar](https://www.opensubtitles.com/pt-BR/consumers)); usuário e senha são opcionais — com eles, os downloads contam na cota da sua conta | O maior acervo e o único que reconhece o arquivo exato. Também identifica a obra, o que deixa a busca nos outros provedores mais precisa. |
| [**SubDL**](https://subdl.com) | Chave de API ([seu painel](https://subdl.com/panel/api)) | Enviado pela comunidade. As legendas vêm em zip; o Subhound extrai o arquivo certo. 50 downloads por dia na chave gratuita. |
| [**SubSource**](https://subsource.net) | Chave de API ([como obter](https://subsource.net/api-docs)) | Filmes e séries em vários idiomas. 60 consultas por minuto na chave gratuita. **Experimental**: escrito a partir da documentação da API e ainda não testado com uma chave real. |
| [**Legendas.net**](https://legendas.net) | E-mail e senha da sua conta | Site brasileiro, só em português. 15 downloads por dia na conta gratuita. |
| [**Gestdown**](https://gestdown.info) | Nada | Espelho do acervo do Addic7ed. Só séries, sem conta. |
| **Arquivo original** | Nada | Não é um site: são as legendas embutidas no próprio vídeo (MKV e MP4). Funciona sem internet e não tem limite. |

Cada provedor pode ser desligado e tem um botão **Testar conexão**, que confere a chave ou o login na hora.
Sem nenhuma chave, o Subhound ainda busca no OpenSubtitles pelo nome e no Gestdown, e extrai as legendas
embutidas; para baixar do OpenSubtitles a chave é obrigatória.

### Como a busca acontece

```mermaid
flowchart LR
    V([Arquivo de vídeo]) --> N["Nome → título, ano,<br/>temporada e episódio"]
    V --> H[Impressão digital do arquivo]
    N --> OS
    H --> OS["OpenSubtitles<br/>identifica a obra"]
    OS -- "código IMDb / TMDB" --> P((em paralelo))
    P --> SD[SubDL]
    P --> SS[SubSource]
    P --> LN[Legendas.net]
    P --> GD[Gestdown]
    OS --> L["Uma lista só, a melhor primeiro"]
    SD --> L
    SS --> L
    LN --> L
    GD --> L
```

O OpenSubtitles vai primeiro porque a resposta dele identifica o filme ou a série; os outros então buscam
por esse código em vez de adivinhar pelo nome do arquivo. Os resultados de cada um entram na lista no
momento em que ele responde. Um provedor que falha (chave errada, cota, rede) é avisado na própria aba e não
interrompe os demais.

## Baixar e abrir

1. Baixe o [**Subhound.exe**](https://github.com/gSalzmann/subhound/releases/latest/download/Subhound.exe)
   e coloque onde quiser — na Área de Trabalho, numa pasta de programas, num pendrive.
2. Dê dois cliques. Não há nada para instalar e não precisa de Python.

Vale saber:

- **SmartScreen do Windows**: o executável não tem assinatura digital, então a primeira abertura pode
  mostrar *"O Windows protegeu o computador"*. Clique em **Mais informações → Executar assim mesmo**. Cada
  versão vem com um `Subhound.exe.sha256` para conferir o download.
- **WebView2**: a janela é desenhada pelo Microsoft Edge WebView2, que já vem no Windows 11 e chega com o
  Edge no Windows 10. Se faltar, o Subhound avisa e oferece a página de download.
- **Abertura**: o arquivo único se descompacta numa pasta temporária toda vez que abre, por isso leva alguns
  segundos para aparecer.
- **Atalho**: `Subhound.exe --atalho` cria o atalho *Subhound* na Área de Trabalho.

### Modo portátil

Por padrão as configurações ficam em `%APPDATA%\Subhound`. Se houver um `config.json` na mesma pasta do
`Subhound.exe` (um arquivo vazio basta), o Subhound usa esse e guarda as configurações, o saldo dos
provedores e o registro de erros nessa pasta — prático num pendrive.

## Como usar

<img src="docs/img/welcome.pt-BR.png" alt="Primeira abertura: a tela inicial com o botão Escolher pasta" width="900">

1. Clique no nome da pasta, no topo (ou em **Escolher pasta** na tela inicial), e escolha onde estão os vídeos.
2. Abra a engrenagem → **Provedores** e preencha as chaves dos provedores que você usa. O **Testar conexão**
   diz na hora se cada um está funcionando.
3. Clique num vídeo e em **Buscar legendas** — ou em **Buscar para todos** para a lista inteira.
4. Clique em **Baixar** na legenda que quiser, ou em **Baixar melhores** para pegar a primeira de cada vídeo
   sem legenda.

A legenda é salva na mesma pasta do vídeo, com o mesmo nome, para que os players a encontrem sozinhos. O
seletor de idioma no topo troca o idioma da busca a qualquer momento.

## Configurações

Abra pela engrenagem. Nada é aplicado antes de clicar em **Salvar**.

| Seção | Opção | Padrão | O que faz |
|---|---|---|---|
| Provedores | Chave liga/desliga de cada provedor | ligado | Deixa o provedor fora das buscas |
| | Credenciais | vazio | Chave de API, ou e-mail e senha, de cada provedor |
| | Testar conexão | — | Confere a chave ou o login, sem salvar |
| Busca | Idioma das legendas | Português (Brasil) | Idioma buscado; também fica no topo da janela |
| | Incluir subpastas | ligado | Procura vídeos nas pastas dentro da pasta escolhida |
| | Ocultar traduções automáticas | desligado | Esconde legendas traduzidas por máquina |
| | Ocultar legendas para surdos (SDH) | desligado | Esconde as que descrevem sons, como `[música]` |
| Download | Nome do arquivo | `Filme.srt` | `Filme.srt` ou `Filme.pt-BR.srt` — com o idioma no nome, Plex, Jellyfin e Kodi identificam a língua |
| | Se o vídeo já tiver legenda | manter as duas | Salva a nova com outro nome, ou substitui a antiga |
| | Salvar em UTF-8 | ligado | Grava as legendas em UTF-8 com BOM, convertendo as antigas (Windows-1252, Shift-JIS) |
| Aparência | Tema | escuro | Escuro ou claro |
| | Cor de destaque | âmbar | Âmbar, coral, vermelho, rosa, roxo, azul, turquesa ou verde |
| | Mostrar pôsteres | ligado | Exibe a capa do filme ou da série depois da busca |
| Sobre | Avisar quando houver versão nova | ligado | Ao abrir, consulta no GitHub a última versão e mostra um botão no topo quando há uma mais nova |
| | Procurar agora | — | Faz a mesma consulta na hora |

O idioma da interface não é uma opção: fica em português quando o Windows está em português e em inglês nos
demais. O idioma padrão das legendas acompanha (Português (Brasil) ou inglês).

Tudo fica em `%APPDATA%\Subhound\config.json` (texto simples; apague o arquivo para recomeçar). O saldo de
downloads anotado para cada provedor fica ao lado, em `cotas.json`, sem nenhuma credencial dentro.

> **Chaves e senhas ficam salvas sem criptografia** nesse arquivo, legíveis por quem tiver acesso ao seu
> usuário do Windows. Não o compartilhe.

## Linha de comando

| Argumento | Efeito |
|---|---|
| `--lang pt` / `--lang en` | Força o idioma da interface (o padrão é seguir o idioma de exibição do Windows) |
| `--atalho [pasta]` | Cria o atalho *Subhound* na Área de Trabalho (ou na pasta indicada) e sai |
| `--autoteste <arquivo>` | Abre a janela, grava em `<arquivo>` (JSON) o que foi carregado e fecha — usado pelo build para conferir o `.exe` |

## Arquivos aceitos

- **Vídeos**: `.mkv` `.mp4` `.avi` `.mov` `.wmv` `.m4v` `.mpg` `.mpeg` `.ts` `.webm` `.flv` `.divx` `.ogm`
- **Um vídeo conta como "com legenda"** quando a pasta tem um `.srt` `.sub` `.ass` `.ssa` ou `.vtt` com o
  mesmo nome (com ou sem o idioma no final)
- **Legendas embutidas** são lidas em `.mkv` `.webm` `.mp4` `.m4v` e `.mov`; um vídeo que só tem legenda
  embutida continua contando como "sem legenda", porque não há arquivo de legenda ao lado dele
- **Pacotes dos provedores**: `.zip` é aberto pelo próprio Python; `.rar` usa o `tar.exe` que vem com o
  Windows 10 e 11

## Solução de problemas

| Sintoma | O que fazer |
|---|---|
| *"O Windows protegeu o computador"* na primeira abertura | O `.exe` não tem assinatura digital. Clique em **Mais informações → Executar assim mesmo** |
| Um aviso diz que o WebView2 não foi encontrado | Aceite abrir a página da Microsoft, instale o *Evergreen Runtime* e abra o Subhound de novo |
| Nada acontece ao abrir o programa | Leia `%APPDATA%\Subhound\erro.log` (ou o `erro.log` ao lado do `.exe`, no modo portátil) — os erros de inicialização são gravados ali |
| A aba de um provedor mostra um **!** vermelho | Clique nela para ler o erro: chave errada, cota esgotada ou site fora do ar |
| "Limite diário de downloads … atingido" | É a cota diária do provedor para a sua conta; a mensagem diz quando ela renova |
| A pastilha de um provedor mostra **?** na barra superior | O provedor ainda não informou o saldo. No OpenSubtitles sem usuário e senha ele só vem na resposta de um download: aparece depois do primeiro |
| O saldo do SubDL ou do Legendas.net não bate com o do site | Ele é uma estimativa (**~**): só conta os downloads feitos pelo Subhound no dia, não os feitos pelo site ou por outro programa |
| A aba *Arquivo original* mostra **0** | O vídeo não traz legendas dentro do arquivo, ou o formato dele não é MKV, WebM, MP4 nem MOV |
| Uma legenda embutida aparece como **Não extraível** | Ela é feita de imagens (PGS, VobSub), não de texto. Transformá-la em `.srt` exigiria reconhecimento de caracteres, que o Subhound não faz |
| A extração de uma legenda embutida demora | O vídeo não tem índice das legendas, então o arquivo inteiro é lido; o botão mostra a porcentagem. Em disco externo ou de rede leva mais tempo |
| A legenda está fora de sincronia | Use **Ajustar sincronia**: um atraso fixo se corrige em segundos; se ela vai se perdendo ao longo do filme, converta a taxa de quadros (23,976 ↔ 25). Ou prefira os resultados *feita para este arquivo* e *nome igual* |
| Os acentos aparecem trocados (`Ã§`, `Ã£`) | Deixe ligado *Configurações → Download → Salvar em UTF-8* e baixe a legenda de novo |
| *Procurar agora* diz que não conseguiu consultar o GitHub | Sem internet, ou a rede bloqueia o GitHub. O aviso de versão é só informativo: o resto do programa não depende dele |

Uma busca que encontra a conexão interrompida é repetida até três vezes antes de mostrar erro.

## Rodar pelo código-fonte

Requisitos: **Windows 10 ou 11** e **[Python](https://www.python.org/downloads/) 3.10 ou mais novo**.

```bat
git clone https://github.com/gSalzmann/subhound.git
cd subhound
python -m pip install -r requirements.txt
```

Depois dê dois cliques em **`subhound.pyw`**. O `criar-atalho.bat` cria o atalho na Área de Trabalho para
essa versão.

## Gerar o executável

```bat
build.bat
```

Ele instala o PyInstaller e gera o `dist\Subhound.exe` (um arquivo só, com o Python e a interface dentro) e
o `dist\Subhound.exe.sha256`. Com `build.bat --testar`, também abre o resultado em cada idioma, no modo
portátil, e confere se a janela carregou.

Todo envio ao repositório é compilado pelo [GitHub Actions](.github/workflows/build.yml), e o `Subhound.exe`
de cada versão é gerado ali, a partir do código da tag, e publicado com o SHA-256.

### Organização

```
subhound.pyw      abre a janela e liga a interface ao núcleo
nucleo.py         o núcleo: provedores, leitura das pastas, correspondência e configuração (só biblioteca padrão)
embutidas.py      lê e extrai as legendas embutidas em MKV e MP4 (só biblioteca padrão, sem ffmpeg)
ajustes.py        ajusta a sincronia e a codificação das legendas (só biblioteca padrão)
ui/index.html     a interface inteira (HTML, CSS e JavaScript num arquivo)
ui/icone.ico      ícone do programa (origem: docs/img/icon.svg)
build.py          gera o Subhound.exe com o PyInstaller · o build.bat chama ele
criar-atalho.bat  cria o atalho na Área de Trabalho ao rodar pelo código-fonte
docs/img/         imagens usadas neste README
```

Todo texto mostrado na tela é escrito nas duas línguas, lado a lado:
`t("texto em português", "English text")`.

## Privacidade

O Subhound não tem telemetria nem servidor próprio. Ele só conversa com os provedores que você deixar
ligados, enviando o que uma busca de legenda precisa: o título tirado do nome do arquivo, temporada e
episódio, o idioma e — no OpenSubtitles — a impressão digital do arquivo. Suas credenciais vão apenas para o
provedor a que pertencem. As legendas embutidas são lidas direto do arquivo de vídeo, sem enviar nada a ninguém.

Com o **aviso de versão nova** ligado, ao abrir o Subhound pergunta à API do GitHub qual é a última versão
publicada. O pedido leva só o nome e a versão do programa; nada sobre você, seus vídeos ou suas contas.
Desligue em *Configurações → Sobre*.

## Aviso

O Subhound é um projeto independente, sem vínculo com OpenSubtitles, SubDL, SubSource, Legendas.net,
Gestdown ou Addic7ed. Ele usa a API pública de cada site com a **sua** conta e dentro dos limites dela. As
legendas pertencem a quem as criou e enviou.

## Histórico de versões

Veja o [CHANGELOG.md](CHANGELOG.md). O que vem pela frente está no [ROADMAP.md](ROADMAP.md).

## Licença

[MIT](LICENSE) — use, modifique e redistribua à vontade, mantendo o aviso de direitos autorais.
