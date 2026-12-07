# Changelog

🇺🇸 English · 🇧🇷 [Português](#-português)

All notable changes to Subhound. Versions follow [Semantic Versioning](https://semver.org/).

## [1.4.0] — 2026-12-07

### Added
- **Adjust sync**: a button next to the video's name shifts the subtitle that is next to it (in seconds,
  earlier or later) and converts its frame rate (23.976, 24 and 25 fps). The window previews when the first
  line will start, and **Undo adjustments** puts the file back as it was while Subhound is open. Works on
  `.srt`, `.vtt`, `.ass` and `.ssa`.
- **Save as UTF-8** (*Settings → Download*, on by default): downloaded and extracted subtitles are written
  as UTF-8 with a BOM, so TVs and players show the accents right. Old Windows-1252 subtitles (and
  Shift-JIS, for Japanese) are converted; the download message says so.
- **New version notice**: on start, Subhound asks GitHub for the latest release and shows a button at the
  top when there is a newer one. It can be turned off, and checked on demand, in the new *Settings → About*.
- [ROADMAP.md](ROADMAP.md) with the features planned for the next versions.

### Fixed
- HTTPS connections no longer fail when Windows has not installed the root certificate a server uses yet:
  Subhound asks Windows to validate the certificate (which installs the official root) and tries again,
  still fully verified.

## [1.3.0] — 2026-12-04

### Added
- **Embedded subtitles**: a new *Original file* tab lists the subtitles already inside the video, in any
  language, and **Extract** saves the chosen one to a file next to the video — no internet, no quota.
- Reads **MKV, WebM, MP4, M4V and MOV**. SRT, ASS/SSA, WebVTT and MP4 text (*tx3g*) are always saved as
  `.srt`; ASS and WebVTT can also be kept in their original format. Image-based subtitles (PGS, VobSub) are
  listed as not extractable.
- The embedded subtitle in the search language goes to the top of the list (*already in the video ·
  guaranteed sync*); the video list shows how many embedded subtitles each video has.
- The extracted file is named by the *Download* options, like a downloaded subtitle.
- No ffmpeg needed: the reader is plain Python (`embutidas.py`). MKV files with a subtitle index are
  extracted in a moment; the others are read in full, with the percentage on the button.

### Changed
- *Download best* ignores embedded subtitles: extracting one is always a manual choice.

## [1.2.0] — 2026-11-26

### Added
- **Download limits always in view**: the top bar shows one chip per active provider with what it still
  lets you download today; clicking it opens a panel with the limit, the renewal time and notes.
- The balance is updated after every download and remembered between sessions in `cotas.json`, next to
  `config.json`. OpenSubtitles reports its own balance, limit and renewal time.
- **SubDL** and **Legendas.net** do not report a balance, so Subhound shows an estimate (`~`) from the
  downloads it made that day; when the SubDL quota runs out, its exact limit and renewal time are shown.

### Changed
- The "N left" pill, which only showed up after a download and for one provider, gave way to the limits
  of every provider.
- On a narrow window the *Subfolders* button shows only its icon, leaving room for the folder.

## [1.1.0] — 2026-11-26

### Added
- **English interface**: every text on screen and every provider message exists in English and Portuguese;
  the program follows the Windows display language (`--lang en` / `--lang pt` forces one).
- **`Subhound.exe`**: a single portable executable — no Python and no installer needed.
- **Portable mode**: a `config.json` next to the program is used instead of `%APPDATA%\Subhound`.
- A warning that offers the download page when Microsoft Edge WebView2 is missing.
- Release builds by **GitHub Actions**, with `Subhound.exe.sha256`.

### Changed
- The default subtitle language follows the interface language (Portuguese (Brazil) or English).
- Numbers follow the interface language (`18K` / `18 mil`, `1.21 GB` / `1,21 GB`).

### Fixed
- The first-run notice asked for credentials "to download movies and series"; it now says subtitles.

## [1.0.0] — 2026-11-26

First release under the name **Subhound** (the program was called *Legendas* while it only searched
OpenSubtitles).

### Added
- **Five providers** in a single search: OpenSubtitles, SubDL, SubSource *(not tested with a live key yet)*,
  Legendas.net and Gestdown.
- **Match marks** on every result: made for this file (hash), same name as the video, or a similarity
  percentage.
- **Progressive search**: providers are queried in parallel and their results appear as each one answers.
- **Provider tabs** with counts; a provider with no results stays in the bar with 0 and explains why.
- **Batch mode**: search for every video and download the best subtitle for each one without a subtitle,
  skipping a provider once its daily quota runs out.
- **Archives**: `.zip` and `.rar` season packs are unpacked and the right episode is picked.
- **Settings** window: providers (with a connection test), search, download and appearance.
- **Dark and light themes**, eight accent colors, posters and titles.
- **Visual identity**: name, logo, icon and a `--atalho` option that creates the Desktop shortcut.

### Changed
- Settings moved to `%APPDATA%\Subhound`; the ones saved under the old name are copied on first run.

---

## 🇧🇷 Português

Todas as mudanças relevantes do Subhound. As versões seguem o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [1.4.0] — 07/12/2026

### Adicionado
- **Ajustar sincronia**: um botão ao lado do nome do vídeo adianta ou atrasa a legenda que está ao lado dele
  (em segundos) e converte a taxa de quadros (23,976, 24 e 25 fps). A janela mostra quando a primeira fala
  vai começar, e **Desfazer ajustes** devolve o arquivo como era, enquanto o Subhound estiver aberto.
  Funciona em `.srt`, `.vtt`, `.ass` e `.ssa`.
- **Salvar em UTF-8** (*Configurações → Download*, ligado por padrão): as legendas baixadas e extraídas são
  gravadas em UTF-8 com BOM, e TVs e players mostram os acentos certos. As antigas em Windows-1252 (e em
  Shift-JIS, no japonês) são convertidas; o aviso do download diz quando isso acontece.
- **Aviso de versão nova**: ao abrir, o Subhound pergunta ao GitHub qual é a última versão e mostra um
  botão no topo quando há uma mais nova. Dá para desligar, e procurar na hora, na nova seção
  *Configurações → Sobre*.
- [ROADMAP.md](ROADMAP.md) com os recursos planejados para as próximas versões.

### Corrigido
- As conexões HTTPS não falham mais quando o Windows ainda não instalou o certificado raiz usado por um
  servidor: o Subhound pede ao Windows para validar o certificado (o que instala a raiz oficial) e tenta de
  novo, sempre com a verificação completa.

## [1.3.0] — 04/12/2026

### Adicionado
- **Legendas embutidas**: a nova aba *Arquivo original* lista as legendas que já estão dentro do vídeo, de
  qualquer idioma, e **Extrair** salva a escolhida num arquivo ao lado do vídeo — sem internet e sem cota.
- Lê **MKV, WebM, MP4, M4V e MOV**. SRT, ASS/SSA, WebVTT e texto de MP4 (*tx3g*) são sempre salvas em
  `.srt`; ASS e WebVTT também podem ser mantidas no formato original. Legendas em imagem (PGS, VobSub)
  aparecem como não extraíveis.
- A legenda embutida no idioma da busca vai para o topo da lista (*já está no vídeo · sincronia
  garantida*); a lista de vídeos mostra quantas legendas embutidas cada um tem.
- O arquivo extraído recebe o nome definido nas opções de *Download*, como uma legenda baixada.
- Não precisa de ffmpeg: o leitor é Python puro (`embutidas.py`). MKV com índice das legendas é extraído
  num instante; os demais são lidos por inteiro, com a porcentagem no botão.

### Alterado
- *Baixar melhores* ignora as legendas embutidas: extrair uma é sempre uma escolha manual.

## [1.2.0] — 26/11/2026

### Adicionado
- **Limites de download sempre à vista**: a barra superior mostra uma pastilha por provedor ligado, com o
  que ele ainda deixa baixar hoje; um clique abre o painel com o limite, a hora da renovação e observações.
- O saldo é atualizado a cada download e lembrado entre uma abertura e outra em `cotas.json`, ao lado do
  `config.json`. O OpenSubtitles informa o próprio saldo, o limite e a hora da renovação.
- O **SubDL** e o **Legendas.net** não informam o saldo, então o Subhound mostra uma estimativa (`~`) a
  partir dos downloads que ele mesmo fez no dia; quando a cota do SubDL acaba, aparecem o limite e a hora da
  renovação exatos.

### Alterado
- A pastilha "N restantes", que só aparecia depois de um download e para um provedor, deu lugar aos
  limites de todos os provedores.
- Na janela estreita o botão *Subpastas* mostra só o ícone, deixando espaço para a pasta.

## [1.1.0] — 26/11/2026

### Adicionado
- **Interface em inglês**: todo texto da tela e toda mensagem dos provedores existe em português e inglês;
  o programa segue o idioma de exibição do Windows (`--lang pt` / `--lang en` força um deles).
- **`Subhound.exe`**: um único executável portátil — sem Python e sem instalador.
- **Modo portátil**: um `config.json` ao lado do programa é usado no lugar de `%APPDATA%\Subhound`.
- Aviso que oferece a página de download quando o Microsoft Edge WebView2 não está instalado.
- Versões compiladas pelo **GitHub Actions**, com `Subhound.exe.sha256`.

### Alterado
- O idioma padrão das legendas acompanha o idioma da interface (Português (Brasil) ou inglês).
- Os números seguem o idioma da interface (`18 mil` / `18K`, `1,21 GB` / `1.21 GB`).

### Corrigido
- O aviso da primeira abertura pedia credenciais "para baixar filmes e séries"; agora fala em legendas.

## [1.0.0] — 26/11/2026

Primeira versão com o nome **Subhound** (o programa se chamava *Legendas* enquanto só buscava no
OpenSubtitles).

### Adicionado
- **Cinco provedores** numa busca só: OpenSubtitles, SubDL, SubSource *(ainda não testado com uma chave
  real)*, Legendas.net e Gestdown.
- **Marcas de correspondência** em cada resultado: feita para este arquivo (hash), nome igual ao do vídeo ou
  porcentagem de semelhança.
- **Busca progressiva**: os provedores são consultados em paralelo e os resultados aparecem conforme cada um
  responde.
- **Abas por provedor** com contagem; o provedor sem resultados continua na barra com 0 e explica o motivo.
- **Lote**: buscar para todos os vídeos e baixar a melhor legenda de cada um sem legenda, pulando o provedor
  cuja cota diária acabou.
- **Pacotes**: temporadas em `.zip` e `.rar` são extraídas e o episódio certo é escolhido.
- Janela de **configurações**: provedores (com teste de conexão), busca, download e aparência.
- **Temas escuro e claro**, oito cores de destaque, pôsteres e títulos.
- **Identidade visual**: nome, logotipo, ícone e a opção `--atalho`, que cria o atalho na Área de Trabalho.

### Alterado
- As configurações passaram para `%APPDATA%\Subhound`; as salvas com o nome antigo são copiadas na primeira
  abertura.
