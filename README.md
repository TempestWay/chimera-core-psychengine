# chimera-core-psychengine

Port em desenvolvimento da Psych Engine 1.0.4 para Chimera 414da0c9 (12/12).
O build Linux gera psychengine.chimeraCore. O core lê o ZIP original do jogo, sem converter músicas.
Nenhum script precisa da instalação de 15/12 ou de pastas Data.

## Abrir Sonic The Funk

1. Use o Chimera de 12/12, revisão 414da0c9. Coloque psychengine.chimeraCore em cores.
2. Crie um projeto de Psych Engine. Em Psych Engine ZIP, selecione sonicthefunk101_40675.zip inteiro.
3. Use 60 Hz para reproduzir os testes. Enter confirma e as setas navegam.
   WASD e as setas tocam as notas. Espaço pula e F3 alterna o contador de FPS.
4. Guarde o pacote exato junto do movie. O Chimera identifica o núcleo pelo pacote.

O alvo é uma versão modificada da Psych. O projeto Haxe específico do Sonic não foi
localizado. Este port continua experimental e não atesta equivalência ao EXE original.

## Evidência da versão

O [GameBanana](https://gamebanana.com/mods/655019) lista sonicthefunk101_40675.zip
com MD5 006499a92792c6a365768a68f77d05e8, igual ao arquivo local.
O ZIP contém o executável, os recursos e os scripts Lua. Não inclui o projeto Haxe da compilação.
A versão 1.0.4 aparece no byte 24250880 de SonicTheFunk.exe, logo depois de psychEngineVersion.
O campo 0.2.8 é a versão do aplicativo em Project.xml.
A [release oficial](https://github.com/ShadowMario/FNF-PsychEngine/releases/tag/1.0.4)
declara 1.0.4 em source/states/MainMenuState.hx.

O teste compare.py compara nomes de classes e métodos visíveis nos binários Windows 64.
O lime.ndll tem o mesmo SHA-256 nas duas distribuições. Sonic contém states.TitleState.startMenu.
A release contém states.TitleState.startIntro e states.FlashingState.
Os dois contêm a identificação LuaJIT 2.1.0-beta2, mas a interface llua difere.
O [commit de maio da biblioteca](https://github.com/superpowers04/linc_luajit/commit/0b2d1298e18328d14e89ce2a742fac3bdbc85c0c)
é um candidato para investigar os métodos de conversão adicionais. A revisão exata usada pelo autor é desconhecida.
A presença de nomes não comprova equivalência das funções ou das regras de julgamento.
O [projeto de terceiros](https://github.com/angelacleide18-tech/SonicTheFunk1/blob/main/source/states/TitleState.hx)
também usa startIntro. Não foi usado como fonte do jogo.

## Verificação local

No PowerShell 7.4 ou superior, execute ./Check.ps1 na pasta deste projeto.
A rotina usa as dependências locais em ../Builds e gera arquivos somente em build/.
O código de origem de cada projeto permanece no respectivo checkout.

| Pasta ou arquivo em Builds | Origem |
|---|---|
| psych-source | ShadowMario/FNF-PsychEngine em 5c67ced49e5a98535298a6daa3f8f4ec79ac8399, incluindo source e assets/embed |
| cne-reference | ToolAssisted-run/chimera-core-codenameengine em e9017fc262bd64e65793798d4bb99b887feea0ca, código MIT de Sergio Martin |
| psych-kit | ToolAssisted-run/chimera-common-minibox em d675069680e060c1307453bc2833b99f3006594e |
| psych-lua | superpowers04/linc_luajit em 1906c4a96f6bb6df66562b3f24c62f4c5bba14a7, conforme setup/unix.sh da engine, para inspeção |
| miniz.zip | [miniz 3.0.2](https://github.com/richgel999/miniz/releases/download/3.0.2/miniz-3.0.2.zip) |
| cc/ziglang | Zig 0.13.0, pacote Python ziglang |
| PsychEngine-Windows64.zip | release 1.0.4, usada para comparação sem executar o EXE |

O leitor C usa miniz. A verificação compara caminhos, tamanhos e CRC dos bytes descompactados
com o diretório original, testa pastas aninhadas e rejeita raízes ambíguas.
O arquivo de referência da detecção é assets/shared/data/introText.txt.
O slot assets recebe o ZIP completo. O sistema virtual apresenta assets, mods e manifest
e inicializa uma cópia gravável de modsList.txt em memória para backend.Mods.updateModList.
O leitor não executa o EXE. O teste do leitor é separado do teste de compilação dos objetos.

prepare.py gera build/PsychEngine e build/waterbox. A camada de plataforma reutiliza
os componentes de Sergio sem importar a gameplay da Codename. O projeto preserva
o TitleState da Psych oficial, habilita Lua e HScript e prepara uma leitura de estado
após cada atualização. Discord, verificação de atualizações, vídeos, tratamento de falhas
do desktop e carregamento em múltiplas threads ficam desativados nesta configuração.
Os recursos externos são fornecidos pelo usuário. Não distribuir o ZIP do mod junto ao core.

## Compilação parcial verificada no Windows

O script BuildPartial.ps1 usa os arquivos já disponíveis em ../Builds. Ele prepara a engine,
confere o ZIP original e gera build/psych-partial.o. O teste de ligação encontrou as 13
entradas verificadas em tests/symbols.py e os nomes das 787 funções Lime que o Haxe solicita.
A presença dos nomes não comprova a execução das funções. Os testes do ZIP conferiram
881 arquivos e 60 scripts Lua. A compilação parcial não usa nenhuma pasta Data.

Dependências adicionais locais incluem psych-tools (Haxe 4.3.7, Neko 2.4.1, hxcpp 4.3.2,
Flixel 5.6.1, OpenFL 9.3.3 e os demais pacotes de haxe.sha256), psych-lime no commit
1c8ecd30eab3f2b5840a9f8abf3887d8be35aa2d com os submódulos de ci/sources.sh
e o arquivo mesa-24.0.9.tar.xz. Os caminhos do Python e do Zig nos scripts PowerShell
correspondem a este computador. O objeto parcial foi feito com Zig e a biblioteca estática
do linc_luajit. Ele ainda depende do ambiente C/C++, do renderizador OSMesa e de símbolos
fornecidos na ligação final. Não é carregável pelo Chimera.

## GitHub Actions

O workflow .github/workflows/linux-deps.yml usa o gatilho manual workflow_dispatch
no repositório privado. O workflow tem permissão de leitura, sem publicação em
Releases, instalação no emulador ou envio de arquivos do mod.

- ci/sources.sh busca as revisões fixas. ci/generate.sh verifica downloads e gera o C++
  da Psych 1.0.4 com suporte a Lua e HScript. Não precisa do ZIP do Sonic.
- linux-deps.sh compila o kit miniBox de 12/12, LLVM 18.1.8 e Mesa 24.0.9.
- ci/guest.sh recompila para a toolchain do miniBox. O LuaJIT é compilado do fonte da
  versão 2.1.0-beta2 com GC64 e JIT desligado para o espaço de endereços do guest.
  A comparação com a biblioteca usada no executável original ainda é necessária.
- O script usa check-wbx.sh do kit. ci/package.py exige um ELF x86-64 já ligado, incorpora
  metadados, janelas e avisos de licença e compara dois empacotamentos. Se tudo passar,
  o workflow guarda psychengine.chimeraCore como artefato da execução por sete dias.
  Ainda falta conferir as licenças antes de qualquer distribuição.

Para validar os scripts localmente, execute ./TestWorkflow.ps1. O teste precisa dos dados da
compilação parcial, do Git para Windows e de ../Builds/actionlint.exe. Ele não executa o workflow.

## Testes no Chimera de 12/12

- Coloque o núcleo em ../Builds/psych-run-N/psychengine.chimeraCore, substituindo N
  pelo número da execução. TestGuest.ps1 -RunId N prepara uma cópia local verificada
  do ZIP e usa cache separado. O ZIP continua fora do repositório.
- `python tests/route.py N --frames 880 --shot 158 --shot 430 --save-at 355`
  gera um movie que abre Break Down, executa duas vezes e compara imagens e o domínio
  Game State. A última etapa restaura o estado salvo e repete o trecho final.
  Use um novo --tag para cada teste. Um savestate pode ocupar mais de 500 MB.
- O descritor mantém deterministic desativado. Testes curtos não comprovam a
  estabilidade de uma partida inteira ou a equivalência ao jogo de Windows.
- O miniBox usa a especificação v3 para não sobrescrever buffers do hxcpp quando
  o LLVM sugere um endereço de memória. O carregamento ocorre em uma única thread.
  O OpenFL usa as fontes padrão DejaVu empacotadas quando precisa de uma substituição.
- A inspeção do EXE identificou a chamada a
  TitleState.startMenu("Menu", "weekStar") no RVA 0xd2cc50. A função no RVA
  0xd2cce0 chama WeekData.setDirectoryFromWeek, Highscore.formatSong,
  Song.loadFromJson, LoadingState.getNextState e MusicBeatState.switchState.
  O adaptador PsychMenu usa esse fluxo apenas com o mod SonicTheFunk ativo e seus
  arquivos de menu presentes. A seleção de músicas continua no Lua do ZIP.
  Essa reimplementação não comprova equivalência de timing, RNG ou pontuação.

## Compatibilidade com o ZIP de Windows

O índice de arquivos compara letras ASCII sem distinguir maiúsculas e minúsculas.
Assim, os nomes indicators.png e pauseBar.png usados por scripts resolvem para
INDICATORS.png e pausebar.png. Os bytes e os nomes no arquivo original permanecem
intactos. O carregador rejeita caminhos ambíguos após essa comparação.

O parâmetro check_only do workflow verifica a geração Haxe, compila cinco unidades
C++, as bibliotecas e o código nativo do guest. Essa opção não compila LLVM,
não faz a ligação e não produz um pacote instalável.
