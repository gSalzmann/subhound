# Roadmap

🇺🇸 English · 🇧🇷 [Português](#-português)

What is planned for Subhound after 1.4.0. Nothing here is promised or dated: the order is a suggestion,
from the most useful and cheapest to the most expensive. Each item says what it does, how it would work and
what to watch out for. Done items move to the [CHANGELOG.md](CHANGELOG.md).

## Next

### "Search subtitles" in the Explorer right-click menu
*Cost: low to medium*

- Right-click a video (or a folder) in Windows Explorer → **Search subtitles with Subhound** opens Subhound
  already on that video or folder.
- A registry entry under `HKEY_CURRENT_USER\Software\Classes` (no administrator needed), pointing at the
  `.exe` with a new `--abrir <path>` argument.
- **Watch out:** the portable `.exe` can be moved, which breaks the entry. So it is an option in the
  settings, with **Install** and **Remove** buttons that check where the `.exe` is now. On Windows 11 the
  entry goes under *Show more options* unless the app is packaged (MSIX), which is out of scope.

### Clean up the subtitle
*Cost: medium*

- Optional cleanups when saving, each with its own switch: remove hearing-impaired tags (`[music]`,
  `(laughs)`, `SPEAKER:`), remove ad lines ("Subtitles by…", web addresses), remove color/font tags.
- It can be applied to a downloaded subtitle or, like the sync adjustment, to one already next to the video.
- **Watch out:** it is easy to delete a real line by mistake (a line that is only a name, or a character
  saying a site's name). Off by default, with a preview of how many lines would change, and undo.

## Later

### Automatic mode for new videos
*Cost: high*

- Subhound stays in the Windows tray, watches the chosen folders and, when a new video arrives, downloads the
  best subtitle on its own, with a Windows notification.
- **Watch out:** it spends the providers' daily quota without you seeing it. Only subtitles marked *made for
  this file* (hash) or *same name* would be downloaded; everything else waits for you. It needs a way to
  start with Windows and a clear off switch.

### Subtitle preview before downloading
*Cost: medium*

- Show the first lines of a result before saving it, to check the language and the quality.
- **Watch out:** on providers with a quota, a preview costs a download. It would only be offered for
  embedded subtitles and for providers without a daily limit (Gestdown).

## On hold

Ideas that were considered and are not planned for now, with the reason.

| Idea | Why it is on hold |
|---|---|
| Automatic sync by the audio | It would need ffmpeg and audio analysis: the `.exe` would stop being small and self-contained. The manual adjustment (1.4.0) covers the common cases |
| Turn image subtitles (PGS, VobSub) into text (OCR) | An OCR engine would take the `.exe` from ~13 MB to over 100 MB, and the quality is uneven |
| Machine translation | It needs a paid account with an outside service and sends the subtitle text out of the computer |
| Put the subtitle inside the MKV | It rewrites the video file, which is risky for a small gain: players already read the `.srt` next to the video |

---

## 🇧🇷 Português

O que está planejado para o Subhound depois da 1.4.0. Nada aqui é promessa nem tem data: a ordem é uma
sugestão, do mais útil e barato para o mais caro. Cada item diz o que faz, como funcionaria e com o que tomar
cuidado. Os itens feitos passam para o [CHANGELOG.md](CHANGELOG.md).

## Próximos

### "Buscar legenda" no botão direito do Explorer
*Custo: baixo a médio*

- Botão direito num vídeo (ou numa pasta) no Explorador de Arquivos → **Buscar legendas com o Subhound**
  abre o Subhound já naquele vídeo ou pasta.
- Uma entrada no registro em `HKEY_CURRENT_USER\Software\Classes` (sem pedir administrador), apontando para
  o `.exe` com um argumento novo, `--abrir <caminho>`.
- **Cuidado:** o `.exe` portátil pode mudar de lugar, e aí a entrada quebra. Por isso é uma opção nas
  configurações, com os botões **Instalar** e **Remover**, que conferem onde o `.exe` está agora. No
  Windows 11 a entrada fica em *Mostrar mais opções*, a menos que o app seja empacotado (MSIX), o que está
  fora do escopo.

### Limpar a legenda
*Custo: médio*

- Limpezas opcionais ao salvar, cada uma com sua chave: tirar as marcações para surdos (`[música]`,
  `(risos)`, `PERSONAGEM:`), tirar as linhas de propaganda ("Legendas por…", endereços de sites), tirar as
  tags de cor e fonte.
- Pode valer para a legenda baixada ou, como o ajuste de sincronia, para uma que já está ao lado do vídeo.
- **Cuidado:** é fácil apagar uma fala de verdade (uma linha que é só um nome, ou um personagem que diz o
  nome de um site). Desligado por padrão, com prévia de quantas falas mudariam, e com desfazer.

## Depois

### Modo automático para vídeos novos
*Custo: alto*

- O Subhound fica na bandeja do Windows, observa as pastas escolhidas e, quando chega um vídeo novo, baixa a
  melhor legenda sozinho, com uma notificação do Windows.
- **Cuidado:** gasta a cota diária dos provedores sem você ver. Só baixaria legendas marcadas como *feita
  para este arquivo* (hash) ou *nome igual*; o resto espera por você. Precisa de um jeito de iniciar com o
  Windows e de uma chave clara para desligar.

### Prévia da legenda antes de baixar
*Custo: médio*

- Mostrar as primeiras falas de um resultado antes de salvar, para conferir o idioma e a qualidade.
- **Cuidado:** nos provedores com cota, a prévia gasta um download. Só seria oferecida para as legendas
  embutidas e para os provedores sem limite diário (Gestdown).

## Em espera

Ideias avaliadas que não estão nos planos por enquanto, com o motivo.

| Ideia | Por que está em espera |
|---|---|
| Sincronia automática pelo áudio | Precisaria do ffmpeg e de análise de áudio: o `.exe` deixaria de ser pequeno e independente. O ajuste manual (1.4.0) resolve os casos comuns |
| Transformar legendas em imagem (PGS, VobSub) em texto (OCR) | Um motor de OCR levaria o `.exe` de ~13 MB para mais de 100 MB, e a qualidade é irregular |
| Tradução automática | Exige uma conta paga num serviço externo e manda o texto das legendas para fora do computador |
| Colocar a legenda dentro do MKV | Reescreve o arquivo de vídeo, o que é arriscado para um ganho pequeno: os players já leem o `.srt` ao lado do vídeo |
