# NEXUS CONTROL

Painel de controle personalizado para Windows 10/11 — Python 3 + PySide6 (Qt 6). Interface em português brasileiro, tema escuro, sem necessidade de internet.

## Recursos
- **Dashboard**: CPU, RAM, armazenamento por unidade, rede, informações do sistema, uptime e favoritos; gráficos em tempo real; widgets ativáveis e reordenáveis ("Personalizar").
- **Hardware**: CPU (uso, frequência, núcleos/threads, histórico), RAM, GPU (modelo, uso, VRAM, temperatura) e temperaturas. Sem sensor → **"Sensor indisponível"**; nada é inventado.
- **Inicialização**: lista Registro (HKCU/HKLM Run) e pastas Inicializar; habilita/desabilita pelo mecanismo StartupApproved (igual ao Gerenciador de Tarefas), **nunca exclui**; abre local do arquivo.
- **Atalhos**: programas, pastas e sites; teclas globais (RegisterHotKey); favoritos; editar/excluir/executar.
- **Arquivos**: organizar por categoria/extensão com **prévia** e **desfazer**; arquivos grandes; duplicados por hash SHA-256 (exclusão só para a Lixeira, com confirmação).
- **Produtividade**: cronômetro, temporizador, Pomodoro, tarefas, metas diárias, histórico, lembretes, tempo de uso do app (SQLite local).
- **Ferramentas**: Gerenciador de Tarefas/Dispositivos, Configurações, Painel de Controle, Gerenciamento/Limpeza de Disco, Monitor de Recursos, msinfo32, CMD e PowerShell (também como administrador, com confirmação).
- **Configurações**: tema, cor de destaque, iniciar com o Windows, bandeja do sistema, intervalo de atualização.

## Dependem de hardware/permissões
| Função | Requisito |
|---|---|
| Temperatura da CPU | O Windows não a expõe nativamente. Mantenha o **LibreHardwareMonitor** em execução (admin); o NEXUS lê via WMI. |
| GPU NVIDIA (uso/VRAM/temp) | `nvidia-smi` (vem com o driver). Outras GPUs: uso e VRAM pelos contadores do Windows; temperatura só via LibreHardwareMonitor. |
| Temperatura de discos | Dependendo do disco/driver, exige executar como **administrador**. |
| Itens de inicialização de "todos os usuários" | Exige **administrador** para alterar. |
| Teclas globais | A combinação não pode estar em uso por outro programa (o app avisa). |

## Compilar (no Windows)
Requisitos: Python 3.10+ (marque "Add to PATH"). Opcional: [Inno Setup 6](https://jrsoftware.org/isdl.php) para o instalador.
```
build.bat            :: dist\NexusControl\NexusControl.exe  + installer\Output\NexusControl_Setup.exe
build.bat onefile    :: dist\NexusControl.exe (arquivo único, portátil; abre um pouco mais devagar)
```
O build cria um ambiente virtual, instala as dependências, gera o ícone, roda os testes e empacota com PyInstaller. O resultado **não exige Python** no computador de destino.

## Executar a partir do código
```
pip install -r requirements.txt
python src\main.py
```

## Estrutura
```
assets/icons     ícone (gerado por tools/make_icon.py)
src/main.py      ponto de entrada
src/nexus/core   config JSON, banco SQLite, tema, amostragem (psutil), utilidades Windows
src/nexus/ui     janela principal, componentes, diálogos
src/nexus/modules/{dashboard,hardware,startup,shortcuts,file_manager,productivity,system_tools,settings}
installer/       script Inno Setup      tests/   testes de lógica e de interface
```
Dados do usuário: `%APPDATA%\NexusControl` (config.json, nexus.db, logs\nexus.log).

## Status da versão do projeto atual

O Nexus Control está funcional em sua versão atual.
As funcionalidades principais estão implementadas e operacionais,
mas o projeto continua em desenvolvimento e pode receber
correções, melhorias e novos recursos.

> **Idioma:** Atualmente, o NEXUS CONTROL está disponível apenas em português brasileiro (PT-BR). O suporte a outros idiomas poderá ser adicionado em versões futuras.
