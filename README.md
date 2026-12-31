<div align="center">

<img src="public/logo.webp" alt="RE:NASCIDO" width="420">

# re-nascido-web

O site do [RE:NASCIDO](https://github.com/juliocesar-jc/re-nascido), o launcher que traz de volta o multiplayer do Resident Evil Re:Verse.

</div>

Projeto de fã, gratuito, sem fins lucrativos e não oficial. Resident Evil e Re:Verse são marcas da Capcom, que não participa deste projeto nem o apoia. O jogo não vem aqui.

*Unofficial, free, non-profit fan project. Resident Evil and Re:Verse are trademarks of Capcom, which neither takes part in this project nor endorses it. The game is not included.*

## O que tem aqui

- **Página inicial em 3D.** Uma delegacia em ruínas, modelada do zero, que muda conforme a rolagem: o saguão apaga, o servidor liga, três medalhas abrem a passagem e o portão mostra o download. Quem está em um aparelho fraco, pediu menos movimento ou economiza dados recebe a mesma página com imagens no lugar do 3D.
- **Sete páginas internas.** Funções, baixar e como jogar, solução de problemas, perguntas, novidades, segurança e aviso legal.
- **Três idiomas.** Português, inglês e espanhol, com as capturas do launcher em cada um.
- **Privacidade.** Sem cookies. O trailer só fala com o YouTube depois de um clique. Na Vercel, as visitas são contadas sem identificar ninguém.

## Tecnologias

Next.js 16, React 19, TypeScript, CSS Modules, next-intl, three.js, postprocessing, GSAP e Lenis. O cenário é feito em Python com o Blender (`bpy`), e a luz é calculada antes e gravada em texturas.

## Rodar

Precisa do Node.js 24.

```bash
npm ci
npm run dev      # http://localhost:3471
npm run types    # confere os tipos
npm run lint
npm run build
```

O teste percorre o site como um visitante: abre cada link e aperta cada botão nos três idiomas, no computador e no celular. Deixe o `npm run dev` aberto em outro terminal e rode:

```bash
npx playwright install chromium firefox
npm run e2e
npm run check
```

## Onde fica cada coisa

| Pasta | O que é |
|---|---|
| `src/app/[locale]` | As páginas |
| `src/components` | As partes das páginas |
| `src/scene` | O 3D no navegador: câmera, luz, chuva, fogo e lanternas |
| `scene` | Os modelos do cenário e o cálculo da luz, em Python |
| `messages` | Os textos, um arquivo por página e por idioma |
| `src/release.ts` | Lê no GitHub a versão publicada: número, tamanho, SHA-256 e endereço do download |
| `src/project.ts` | Endereços do projeto e a versão de reserva, usada se o GitHub não responder na hora de gerar o site |
| `e2e/` | Testes que usam o site como uma pessoa usaria |

Quando sai uma versão nova do launcher, o botão e os dados do download mudam sozinhos em até 20 minutos. A página de novidades mostra o número e o link; as notas dela são escritas à mão.

Com a variável `CONTACT_EMAIL`, o aviso legal mostra um contato privado. Sem ela, não mostra nada.

Ao trocar uma imagem das páginas, dê a ela um nome novo: as versões reduzidas ficam guardadas por até um mês.

### Variáveis

| Nome | Para quê |
|---|---|
| `NEXT_PUBLIC_OPEN` | `1` libera o site para os buscadores. Sem ela, o site pede para não ser indexado |
| `NEXT_PUBLIC_SITE` | Endereço público, usado nos links de compartilhamento. Na Vercel, sem ela, vale o endereço do projeto |

### Publicar

O `vercel.json` impede que um envio para a `main` publique o site sozinho. Para abrir o site ao público, tire essa trava, defina `NEXT_PUBLIC_OPEN=1` e publique em produção.

### Refazer o cenário

Só é preciso para mudar os modelos. Usa Python 3.13 com `bpy`, `numpy`, `scipy` e `pillow`. As texturas são desenhadas por `scene/textures.py` e pelo próprio arquivo de cada peça.

```bash
export PYTHON=python3                          # o Python que tem o bpy
SCRIPT=station.py scene/run.sh bake 2048 72    # calcula a luz: cerca de 25 minutos com 6 núcleos
SCRIPT=station.py scene/run.sh pack            # grava em public/scene
node scripts/stills.mjs public/scene 1920 1080 quality    # fotos do cenário, com o npm run dev aberto
node scripts/stills.mjs public/scene 1080 1920 quality    # as mesmas, para celular
```

O pano da estátua é uma simulação: refeito do zero com `goddess.py`, ele cai de outro jeito.

## Licença e direitos

O código e o cenário 3D estão sob a [licença MIT](LICENSE). As imagens do jogo que aparecem nas capturas, nos vídeos e na tela do computador do cenário são da Capcom e ficam fora dela. As fontes seguem a SIL Open Font License.

É titular de algum direito e quer a retirada de algo? [Abra uma issue](https://github.com/juliocesar-jc/re-nascido/issues) dizendo o que é e onde está.
