"""Español (Latinoamérica). Chave: o texto em português exatamente como aparece no código.

Espanhol neutro latino-americano, tratando o usuário por "tú". Termos fixos: backup = "respaldo",
log = "log", prévia = "vista previa", pendência = "instalación pendiente", diário = "diario".
O teste tests/test_i18n.py acusa texto novo sem tradução, tradução sobrando e campos {x} diferentes.
"""

TEXTOS: dict[str, str] = {
    '.pak de mod (o nome no jogo aparece ao lado)':
        '.pak de mod (el nombre en el juego aparece al lado)',
    'Há mods em .pak na pasta pak_mods, e quem carrega essa pasta é o REFramework.':
        'Hay mods .pak en la carpeta pak_mods, y quien carga esa carpeta es REFramework.',
    'Mod em .pak no lugar antigo':
        'Mod .pak en el lugar antiguo',
    'Os mods em .pak estão em pak_mods, mas a opção que carrega essa pasta está desligada. No jogo, abra o menu do REFramework (Insert), PAK Directory Loading, marque Enable e reinicie o jogo.':
        'Los mods .pak están en pak_mods, pero la opción que carga esa carpeta está desactivada. En el juego, abre el menú de REFramework (Insert), PAK Directory Loading, marca Enable y reinicia el juego.',
    'REFramework com a pasta pak_mods desligada':
        'REFramework con la carpeta pak_mods desactivada',
    '{lista} foi instalado como patch numerado na pasta do jogo, e neste jogo ele pode não carregar. Desinstale e instale o mod de novo: ele vai para a pasta pak_mods, que o REFramework carrega.':
        '{lista} se instaló como parche numerado en la carpeta del juego, y en este juego puede no cargar. Desinstala e instala el mod de nuevo: irá a la carpeta pak_mods, que REFramework carga.',
    ' (pasta do jogo não existe mais)':
        ' (la carpeta del juego ya no existe)',
    '%d/%m/%Y %H:%M':
        '%d/%m/%Y %H:%M',
    "'{nome}' está comprimido de um jeito anormal (possível zip bomba). Nada foi extraído.":
        "'{nome}' está comprimido de forma anormal (posible zip bomba). No se extrajo nada.",
    "'{nome}' é maior do que o zip declara. Nada foi instalado.":
        "'{nome}' es más grande de lo que declara el zip. No se instaló nada.",
    '(recomendado)':
        '(recomendado)',
    '(vazio)':
        '(vacío)',
    '... e mais {n}.':
        '... y {n} más.',
    '1. Só baixa dos repositórios oficiais do praydog no GitHub, por HTTPS.\n2. Confere o SHA-256 do arquivo com o que o GitHub publicou para aquela release.\n3. Confere que o zip só tem arquivos do REFramework.\n4. Instala com backup: desinstalar devolve o que havia antes.':
        '1. Solo descarga de los repositorios oficiales de praydog en GitHub, por HTTPS.\n2. Compara el SHA-256 del archivo con el que GitHub publicó para esa release.\n3. Verifica que el zip solo tenga archivos de REFramework.\n4. Instala con respaldo: al desinstalar vuelve lo que había antes.',
    'A assinatura do SHA256SUMS.txt não confere com a chave do mantenedor: esta release pode ter sido adulterada. Atualização cancelada. Não instale esta versão por fora e avise o mantenedor na aba Security do GitHub.':
        'La firma de SHA256SUMS.txt no coincide con la clave del mantenedor: esta release puede haber sido alterada. Actualización cancelada. No instales esta versión por fuera y avisa al mantenedor en la pestaña Security de GitHub.',
    'A logo não muda: ela é neutra de propósito, para combinar com qualquer cor.':
        'El logo no cambia: es neutro a propósito, para combinar con cualquier color.',
    'A pasta do jogo aceita escrita':
        'La carpeta del juego permite escritura',
    'A pasta do jogo está bloqueada para escrita':
        'La carpeta del juego está bloqueada para escritura',
    'A pasta passa de {gb} GB. Isso não parece um mod.':
        'La carpeta supera los {gb} GB. Esto no parece un mod.',
    'A pasta tem arquivos demais ({n}). Isso não parece um mod.':
        'La carpeta tiene demasiados archivos ({n}). Esto no parece un mod.',
    "A pasta tem um atalho de sistema (link) em '{nome}'. Por segurança, importe um .zip ou copie os arquivos de verdade.":
        "La carpeta tiene un acceso directo del sistema (enlace) en '{nome}'. Por seguridad, importa un .zip o copia los archivos reales.",
    'A release {versao} de github.com/{repo} não publicou o SHA-256 do zip. Sem ele o Mod Manager não instala o framework.':
        'La release {versao} de github.com/{repo} no publicó el SHA-256 del zip. Sin él, el Mod Manager no instala el framework.',
    'Outro arquivo com o mesmo nome ({nome}) já entrou neste lote. Renomeie um deles e importe de novo.':
        'Otro archivo con el mismo nombre ({nome}) ya entró en este lote. Cambia el nombre de uno de ellos e impórtalo de nuevo.',
    'O GitHub respondeu num formato inesperado. Tente de novo mais tarde.':
        'GitHub respondió en un formato inesperado. Inténtalo de nuevo más tarde.',
    'A release {versao} de github.com/{repo} não tem o zip esperado. Arquivos da release: {lista}':
        'La release {versao} de github.com/{repo} no tiene el zip esperado. Archivos de la release: {lista}',
    'A versão antiga não saiu por completo; nada foi instalado. {avisos}':
        'La versión anterior no se quitó por completo; no se instaló nada. {avisos}',
    'ATENÇÃO: {motivo}\n\nO dinput8.dll roda dentro do jogo com as mesmas permissões dele. Só instale se você sabe de onde veio este arquivo.':
        'ATENCIÓN: {motivo}\n\nEl dinput8.dll se ejecuta dentro del juego con los mismos permisos que él. Instálalo solo si sabes de dónde salió este archivo.',
    'Abre o desinstalador do Windows. Antes de apagar o programa, ele pergunta se você quer devolver os jogos ao original ou manter os mods instalados.':
        'Abre el desinstalador de Windows. Antes de borrar el programa, pregunta si quieres devolver los juegos al original o mantener los mods instalados.',
    'Abrindo {jogo}...':
        'Abriendo {jogo}...',
    'Abrir logs':
        'Abrir logs',
    'Abrir o jogo só funciona no Windows.':
        'Abrir el juego solo funciona en Windows.',
    'Abrir pasta de dados':
        'Abrir carpeta de datos',
    'Abrir pasta do jogo':
        'Abrir carpeta del juego',
    'Abrir pasta do pacote':
        'Abrir carpeta del paquete',
    'Acha seus jogos':
        'Encuentra tus juegos',
    'Addon de {base}':
        'Addon de {base}',
    'Addon não encontrado na biblioteca: {chave}. Importe o pacote de novo.':
        'Addon no encontrado en la biblioteca: {chave}. Importa el paquete de nuevo.',
    'Adicionando jogo...':
        'Agregando juego...',
    'Adicionar pasta...':
        'Agregar carpeta...',
    'Agora não':
        'Ahora no',
    'Ainda não há nada para desfazer neste jogo.':
        'Todavía no hay nada que deshacer en este juego.',
    'Alguns mods não foram importados':
        'Algunos mods no se importaron',
    'Ao abrir, consultar o GitHub se saiu uma versão nova (só avisa, nunca baixa sozinho)':
        'Al abrir, consultar en GitHub si salió una versión nueva (solo avisa, nunca descarga por su cuenta)',
    'Ao jogar':
        'Al jugar',
    'Apagando...':
        'Borrando...',
    'Apagar':
        'Borrar',
    "Apagar o perfil '{nome}'? Os mods instalados não mudam.":
        "¿Borrar el perfil '{nome}'? Los mods instalados no cambian.",
    'Apagar pacotes sem uso...':
        'Borrar paquetes sin uso...',
    'Apagar perfil':
        'Borrar perfil',
    'Apagar tudo mesmo assim':
        'Borrar todo de todos modos',
    'Apagar {n} pacote sem uso e liberar {tamanho}? Nenhum jogo é alterado; para usá-lo de novo, importe o arquivo outra vez.':
        '¿Borrar {n} paquete sin uso y liberar {tamanho}? Ningún juego cambia; para usarlo de nuevo, importa el archivo otra vez.',
    'Apagar {n} pacotes sem uso e liberar {tamanho}? Nenhum jogo é alterado; para usar um deles de novo, importe o arquivo outra vez.':
        '¿Borrar {n} paquetes sin uso y liberar {tamanho}? Ningún juego cambia; para usar uno de nuevo, importa el archivo otra vez.',
    'Aparência':
        'Apariencia',
    'Aplica os ajustes de r6/tweaks (.yaml e .tweak).':
        'Aplica los ajustes de r6/tweaks (.yaml y .tweak).',
    'Aplicado: {lista}':
        'Aplicado: {lista}',
    'Aplicando mudanças...':
        'Aplicando cambios...',
    'Aplicar':
        'Aplicar',
    'Aplicar perfil...':
        'Aplicar perfil...',
    'Aplicar um perfil desinstala o que sobra e instala o que falta, sempre com prévia.':
        'Aplicar un perfil desinstala lo que sobra e instala lo que falta, siempre con vista previa.',
    'Aplicar {n} mudança':
        'Aplicar {n} cambio',
    'Aplicar {n} mudanças':
        'Aplicar {n} cambios',
    'Arquivo':
        'Archivo',
    'Arquivo não encontrado: {caminho}':
        'Archivo no encontrado: {caminho}',
    'Arquivos .zip...':
        'Archivos .zip...',
    'Arquivos dos mods no lugar':
        'Archivos de los mods en su lugar',
    'Arquivos soltos (natives) liberados':
        'Archivos sueltos (natives) habilitados',
    'Arquivos soltos desligados no REFramework':
        'Archivos sueltos deshabilitados en REFramework',
    'Atenção':
        'Atención',
    'Atividade':
        'Actividad',
    'Atualizar':
        'Actualizar',
    'Atualizar agora':
        'Actualizar ahora',
    'Atualizar para {versao}':
        'Actualizar a {versao}',
    'Atualizar todos ({n})...':
        'Actualizar todos ({n})...',
    'Atualizar todos...':
        'Actualizar todos...',
    'Atualizar...':
        'Actualizar...',
    'Atualização do Mod Manager':
        'Actualización del Mod Manager',
    'Atualizações costumam quebrar o REFramework e mods de script. Se der erro, instale o REFramework mais novo. Marque como visto para parar este aviso.':
        'Las actualizaciones suelen romper REFramework y los mods de script. Si hay errores, instala el REFramework más reciente. Marca como visto para dejar de ver este aviso.',
    'Atualizações costumam quebrar os frameworks e os mods de script. Se der erro, atualize os frameworks pela aba Frameworks. Marque como visto para parar este aviso.':
        'Las actualizaciones suelen romper los frameworks y los mods de script. Si hay errores, actualiza los frameworks desde la pestaña Frameworks. Márcalo como visto para quitar este aviso.',
    'Atualizações do Mod Manager':
        'Actualizaciones del Mod Manager',
    'Atualizações podem quebrar mods. Se der erro, procure versões novas deles. Marque como visto.':
        'Las actualizaciones pueden romper mods. Si hay errores, busca versiones nuevas de ellos. Márcalo como visto.',
    'Automática (pelos arquivos)':
        'Automática (por los archivos)',
    'Autor':
        'Autor',
    'Avançado':
        'Avanzado',
    'Avisos:':
        'Avisos:',
    'Azul-gelo':
        'Azul hielo',
    'Backup de tudo':
        'Respaldo de todo',
    'Baixando a versão {v}...':
        'Descargando la versión {v}...',
    'Baixando {nome}...':
        'Descargando {nome}...',
    'Baixou e instalou o REFramework {versao} de github.com/{repo} (SHA-256 {sha}, {conferido})':
        'Descargó e instaló REFramework {versao} desde github.com/{repo} (SHA-256 {sha}, {conferido})',
    'Baixou e instalou {nome} {versao} de github.com/{repo} (SHA-256 {sha}, conferido com o publicado)':
        'Descargó e instaló {nome} {versao} de github.com/{repo} (SHA-256 {sha}, verificado con el publicado)',
    'Bem-vindo':
        'Bienvenido',
    'Bem-vindo ao BestaFera Mod Manager':
        'Bienvenido a BestaFera Mod Manager',
    'BestaFera Mod Manager {versao}, por NegativoPai. Código aberto, licença GPLv3.':
        'BestaFera Mod Manager {versao}, por NegativoPai. Código abierto, licencia GPLv3.',
    'Biblioteca que muitos mods de redscript pedem.':
        'Biblioteca que piden muchos mods de redscript.',
    'Buscar de novo':
        'Buscar de nuevo',
    'Buscar por nome ou autor':
        'Buscar por nombre o autor',
    'Calculando...':
        'Calculando...',
    'Caminho inválido no pacote: {caminho}':
        'Ruta inválida en el paquete: {caminho}',
    'Caminho sai da pasta permitida: {caminho}':
        'La ruta sale de la carpeta permitida: {caminho}',
    'Cancelando...':
        'Cancelando...',
    'Cancelar':
        'Cancelar',
    'Carrega os plugins em DLL (red4ext/plugins). Base do ArchiveXL, TweakXL e Codeware.':
        'Carga los plugins en DLL (red4ext/plugins). Base de ArchiveXL, TweakXL y Codeware.',
    'Carregando mods...':
        'Cargando mods...',
    'Categoria':
        'Categoría',
    'Cinza':
        'Gris',
    'Clique em Procurar jogos ou em Adicionar pasta.':
        'Haz clic en Buscar juegos o en Agregar carpeta.',
    'Com atualização':
        'Con actualización',
    'Começar':
        'Empezar',
    'Como o Mod Manager confere o download':
        'Cómo verifica la descarga el Mod Manager',
    'Como o Mod Manager confere os frameworks':
        'Cómo el Mod Manager verifica los frameworks',
    'Comparando com as releases oficiais...':
        'Comparando con las releases oficiales...',
    'Compila os mods .reds de r6/scripts quando o jogo abre.':
        'Compila los mods .reds de r6/scripts cuando el juego se abre.',
    'Conexões feitas nesta sessão ({n}):':
        'Conexiones hechas en esta sesión ({n}):',
    'Conferindo arquivo {feito} de {total}...':
        'Verificando archivo {feito} de {total}...',
    'Conferindo arquivos dos mods...':
        'Verificando archivos de los mods...',
    'Conferindo arquivos...':
        'Verificando archivos...',
    'Conferindo instalações interrompidas...':
        'Buscando instalaciones interrumpidas...',
    'Conferir arquivos dos mods':
        'Verificar archivos de los mods',
    'Conferiu os arquivos pelo SHA-256. Arquivos de mod: {n}; originais no backup: {b}; problemas: {p}':
        'Verificó los archivos por SHA-256. Archivos de mod: {n}; originales en el respaldo: {b}; problemas: {p}',
    'Conferiu {n} arquivo(s) de mod e {b} original(is) no backup: {p} problema(s)':
        'Verificó {n} archivo(s) de mod y {b} original(es) en el respaldo: {p} problema(s)',
    'Configurações':
        'Configuración',
    'Confirmar':
        'Confirmar',
    'Conflito com addon já instalado: {donos}. Desinstale-o antes ({n} arquivo em comum).':
        'Conflicto con un addon ya instalado: {donos}. Desinstálalo antes ({n} archivo en común).',
    'Conflito com addon já instalado: {donos}. Desinstale-o antes ({n} arquivos em comum).':
        'Conflicto con un addon ya instalado: {donos}. Desinstálalo antes ({n} archivos en común).',
    'Conflito com outro addon: {lista}':
        'Conflicto con otro addon: {lista}',
    'Consulta a release mais recente no GitHub e mostra a versão e o SHA-256 antes de instalar.':
        'Consulta la release más reciente en GitHub y muestra la versión y el SHA-256 antes de instalar.',
    'Consultando o GitHub...':
        'Consultando GitHub...',
    'Consultar no VirusTotal':
        'Consultar en VirusTotal',
    'Consultar o dinput8.dll no VirusTotal':
        'Consultar el dinput8.dll en VirusTotal',
    'Continuar':
        'Continuar',
    'Copiar SHA-256':
        'Copiar SHA-256',
    'Cor de destaque':
        'Color de acento',
    'Correção desconhecida: {codigo}':
        'Corrección desconocida: {codigo}',
    'Correção do diagnóstico: {resultado}':
        'Corrección del diagnóstico: {resultado}',
    'Corrigindo...':
        'Corrigiendo...',
    'Corrigir':
        'Corregir',
    'Código nativo: roda dentro do jogo com as mesmas permissões dele.':
        'Código nativo: se ejecuta dentro del juego con los mismos permisos que él.',
    'Código novo ou alterado (DLL/Lua), confira na prévia antes de aplicar: {lista}':
        'Código nuevo o modificado (DLL/Lua), revísalo en la vista previa antes de aplicar: {lista}',
    'Código-fonte no GitHub':
        'Código fuente en GitHub',
    'DLL (código nativo)':
        'DLL (código nativo)',
    'DLLs rodam dentro do jogo com as mesmas permissões dele: podem fazer qualquer coisa no seu PC. Só continue se você confia no autor. O SHA-256 de cada uma está na lista; clique com o botão direito para consultar no VirusTotal (só o hash é consultado, o arquivo não sai do seu PC).':
        'Las DLL se ejecutan dentro del juego con los mismos permisos que él: pueden hacer cualquier cosa en tu PC. Continúa solo si confías en el autor. El SHA-256 de cada una está en la lista; haz clic derecho para consultarlo en VirusTotal (solo se consulta el hash, el archivo no sale de tu PC).',
    'Dados do Mod Manager: {total} (biblioteca de mods {biblioteca}, backups {backups}).':
        'Datos del Mod Manager: {total} (biblioteca de mods {biblioteca}, respaldos {backups}).',
    'Deixa mods .archive adicionarem itens e roupas novos (arquivos .xl).':
        'Permite que los mods .archive agreguen ítems y ropa nuevos (archivos .xl).',
    'Deixar o Mod Manager aberto':
        'Dejar el Mod Manager abierto',
    'Desatualizado: a versão {v} está disponível. Clique para ver as novidades e atualizar.':
        'Desactualizado: la versión {v} está disponible. Haz clic para ver las novedades y actualizar.',
    'Descartar':
        'Descartar',
    "Descartar a instalação pendente? O jogo não é mexido; o diário e os backups vão para a pasta 'alterados' dos dados do Mod Manager.":
        "¿Descartar la instalación pendiente? El juego no se toca; el diario y los respaldos van a la carpeta 'alterados' de los datos del Mod Manager.",
    'Descartar pendência...':
        'Descartar instalación pendiente...',
    'Descartou uma instalação pendente (arquivos do jogo não mexidos)':
        'Descartó una instalación pendiente (archivos del juego sin tocar)',
    'Desfazer':
        'Deshacer',
    'Desfazer última aplicação...':
        'Deshacer última aplicación...',
    'Desfez a última aplicação (mudanças: {n})':
        'Deshizo la última aplicación (cambios: {n})',
    'Desfez a última aplicação ({n} mudança(s))':
        'Deshizo la última aplicación ({n} cambio(s))',
    'Desfez uma instalação que tinha sido interrompida':
        'Deshizo una instalación que se había interrumpido',
    'Desinstalando REFramework...':
        'Desinstalando REFramework...',
    'Desinstalando {nome}...':
        'Desinstalando {nome}...',
    'Desinstalando...':
        'Desinstalando...',
    'Desinstalar':
        'Desinstalar',
    'Desinstalar agora...':
        'Desinstalar ahora...',
    'Desinstalar o BestaFera Mod Manager':
        'Desinstalar BestaFera Mod Manager',
    'Desinstalar o Mod Manager':
        'Desinstalar el Mod Manager',
    'Desinstalar o Mod Manager...':
        'Desinstalar el Mod Manager...',
    'Desinstalar o REFramework? Mods de script param de funcionar até instalar de novo.':
        '¿Desinstalar REFramework? Los mods de script dejan de funcionar hasta que lo instales de nuevo.',
    'Desinstalar o {nome}? Os mods que dependem dele param de funcionar.':
        '¿Desinstalar {nome}? Los mods que dependen de él dejan de funcionar.',
    'Desinstalar todos...':
        'Desinstalar todos...',
    'Desinstalar {nome}?':
        '¿Desinstalar {nome}?',
    'Desinstalar {n} mod?':
        '¿Desinstalar {n} mod?',
    'Desinstalar {n} mods?':
        '¿Desinstalar {n} mods?',
    'Desinstale antes os addons deste pacote: {lista}':
        'Primero desinstala los addons de este paquete: {lista}',
    'Desinstalou {nome} {versao}':
        'Desinstaló {nome} {versao}',
    'Diagnóstico':
        'Diagnóstico',
    'Dica: arraste um ou vários .zip para esta janela':
        'Consejo: arrastra uno o varios .zip a esta ventana',
    'Disponível só no Windows.':
        'Disponible solo en Windows.',
    'Dê um nome ao perfil.':
        'Ponle un nombre al perfil.',
    'Ele precisa também de: {lista}.':
        'También necesita: {lista}.',
    'Ele roda código dentro do jogo, com as mesmas permissões do jogo.':
        'Ejecuta código dentro del juego, con los mismos permisos del juego.',
    'Ele só usa a internet quando você pede (baixar uma ferramenta de jogo, como o REFramework, ou procurar e baixar atualizações), e só no GitHub.':
        'Solo usa internet cuando tú lo pides (descargar una herramienta de juego, como REFramework, o buscar y descargar actualizaciones), y solo en GitHub.',
    'Endereço fora da lista permitida, bloqueado: {host}':
        'Dirección fuera de la lista permitida, bloqueada: {host}',
    'Entendo que DLLs rodam dentro do jogo e confio na origem deste mod':
        'Entiendo que las DLL se ejecutan dentro del juego y confío en el origen de este mod',
    'Erro inesperado':
        'Error inesperado',
    'Erro inesperado: {erro}. Os detalhes estão no log (Configurações > Abrir logs).':
        'Error inesperado: {erro}. Los detalles están en el log (Configuración > Abrir logs).',
    'Erros recentes no log do REFramework':
        'Errores recientes en el log de REFramework',
    'Escolha a pasta do mod':
        'Elige la carpeta del mod',
    'Escolha os mods':
        'Elige los mods',
    'Espaço em disco':
        'Espacio en disco',
    'Espere a operação em andamento terminar para atualizar.':
        'Espera a que termine la operación en curso para actualizar.',
    'Espere a operação em andamento terminar para desinstalar.':
        'Espera a que termine la operación en curso para desinstalar.',
    'Espere a operação em andamento terminar para fechar.':
        'Espera a que termine la operación en curso para cerrar.',
    'Esquecendo registro...':
        'Olvidando registro...',
    'Esquecer registro':
        'Olvidar registro',
    'Esquecer registro (não mexe no jogo)...':
        'Olvidar registro (no toca el juego)...',
    'Esqueceu o registro de {chave} (arquivos do jogo não mexidos)':
        'Olvidó el registro de {chave} (archivos del juego sin tocar)',
    'Essa versão já está instalada; instalar de novo repõe os arquivos.':
        'Esta versión ya está instalada; instalarla de nuevo repone los archivos.',
    'Esse arquivo é o carregador do REFramework. Um mod que troca ele pode desligar o REFramework oficial. Prefira instalar o REFramework pela aba REFramework.':
        'Este archivo es el cargador de REFramework. Un mod que lo reemplace puede desactivar el REFramework oficial. Mejor instala REFramework desde la pestaña REFramework.',
    'Esse zip não parece ser o REFramework (não tem o dinput8.dll na raiz).':
        'Este zip no parece ser REFramework (no tiene el dinput8.dll en la raíz).',
    'Esse zip tem arquivos que não são do REFramework: {lista}':
        'Este zip tiene archivos que no son de REFramework: {lista}',
    'Esses arquivos estão no jogo, mas não foram instalados pelo Mod Manager (outro gerenciador de mods ou cópia à mão). Eles vão para o backup e voltam ao desinstalar daqui, mas o outro gerenciador pode não saber disso. Se possível, desinstale o mod antigo por ele antes.':
        'Estos archivos están en el juego, pero no los instaló el Mod Manager (otro gestor de mods o copiados a mano). Van al respaldo y vuelven al desinstalar desde aquí, pero el otro gestor puede no saberlo. Si puedes, desinstala antes el mod viejo con él.',
    'Esta cópia não foi instalada pelo instalador (roda pelo código-fonte ou de uma pasta copiada), então não tem desinstalador. Para removê-la, apague a pasta.':
        'Esta copia no se instaló con el instalador (se ejecuta desde el código fuente o desde una carpeta copiada), así que no tiene desinstalador. Para quitarla, borra la carpeta.',
    'Esta cópia não foi instalada pelo instalador, então não se atualiza sozinha. Baixe a versão nova pela página do GitHub.':
        'Esta copia no se instaló con el instalador, así que no se actualiza sola. Descarga la versión nueva desde la página de GitHub.',
    'Esta pasta tem {n} arquivo .zip dentro, e não um mod. Importe o .zip direto pelo Importar mod > Arquivos .zip.':
        'Esta carpeta tiene {n} archivo .zip adentro, no un mod. Importa el .zip directamente con Importar mod > Archivos .zip.',
    'Esta pasta tem {n} arquivos .zip dentro, e não um mod. Importe os .zip direto pelo Importar mod > Arquivos .zip (dá para escolher todos de uma vez).':
        'Esta carpeta tiene {n} archivos .zip adentro, no un mod. Importa los .zip directamente con Importar mod > Archivos .zip (puedes elegirlos todos a la vez).',
    'Esta release não publicou o SHA-256, então o Mod Manager não consegue conferir o arquivo além da origem (github.com/{repo}). Instalar mesmo assim?':
        'Esta release no publicó el SHA-256, así que el Mod Manager no puede verificar el archivo más allá del origen (github.com/{repo}). ¿Instalar de todos modos?',
    'Esta versão do pacote não tem addons que estão instalados ({lista}). Desinstale-os antes de importar.':
        'Esta versión del paquete no tiene addons que están instalados ({lista}). Desinstálalos antes de importar.',
    'Esta versão não traz um instalador assinado que o Mod Manager consiga conferir, então não dá para atualizar por aqui. Não instale um arquivo baixado por fora sem conferir a assinatura (docs/ASSINATURA.md no GitHub).':
        'Esta versión no trae un instalador firmado que el Mod Manager pueda verificar, así que no se puede actualizar desde aquí. No instales un archivo descargado por fuera sin verificar la firma (docs/ASSINATURA.md en GitHub).',
    'Esta versão não trouxe notas.':
        'Esta versión no trae notas.',
    'Estado':
        'Estado',
    "Este jogo ainda tem mods instalados pelo Mod Manager. Use 'Restaurar jogo original' antes de tirá-lo da lista.":
        "Este juego todavía tiene mods instalados por el Mod Manager. Usa 'Restaurar juego original' antes de quitarlo de la lista.",
    'Este lote tem {n} DLL (código nativo)':
        'Este lote tiene {n} DLL (código nativo)',
    'Este mod parece ser de {outro}, não de {jogo}. Nada foi importado.':
        'Este mod parece ser de {outro}, no de {jogo}. No se importó nada.',
    'Este mod precisa do {nome}, que está suspenso no Mod Manager. {motivo} Nada foi importado.':
        'Este mod necesita {nome}, que está suspendido en el Mod Manager. {motivo} No se importó nada.',
    'Este pacote parece ser o REFramework. Instale-o pela aba REFramework, que confere a origem e o SHA-256.':
        'Este paquete parece ser REFramework. Instálalo desde la pestaña REFramework, que verifica el origen y el SHA-256.',
    'Este pacote traz arquivos do {nomes}. Frameworks não entram como mod: instale-os pela aba Frameworks, que confere a origem e o SHA-256. Nada foi importado.':
        'Este paquete trae archivos de {nomes}. Los frameworks no entran como mod: instálalos desde la pestaña Frameworks, que verifica el origen y el SHA-256. No se importó nada.',
    'Este pacote é de {nomes}, que o Mod Manager ainda não instala neste jogo. Nada foi importado.':
        'Este paquete es de {nomes}, que el Mod Manager todavía no instala en este juego. No se importó nada.',
    'Este zip é idêntico ao {nome} da release {versao} (github.com/{repo}). Instalar?':
        'Este zip es idéntico a {nome} de la release {versao} (github.com/{repo}). ¿Instalar?',
    'Estes mods não vão rodar sem o framework: {lista}. Instale pela aba Frameworks.':
        'Estos mods no van a funcionar sin el framework: {lista}. Instálalo desde la pestaña Frameworks.',
    'Falhou: {detalhe}':
        'Falló: {detalhe}',
    'Fechar o Mod Manager':
        'Cerrar el Mod Manager',
    "Ficou um buraco na numeração dos .pak antes de {arquivo}, que não é do Mod Manager. O jogo pode ignorar os .pak depois do buraco. Use 'Verificar arquivos' da loja do jogo e reinstale os mods em .pak.":
        "Quedó un hueco en la numeración de los .pak antes de {arquivo}, que no es del Mod Manager. El juego puede ignorar los .pak después del hueco. Usa 'Verificar archivos' de la tienda del juego y reinstala los mods en .pak.",
    'Foram trocados por fora (atualização do jogo ou outro programa)':
        'Reemplazados desde fuera (actualización del juego u otro programa)',
    'Formato não suportado: use .zip ou uma pasta ({nome}).':
        'Formato no compatible: usa un .zip o una carpeta ({nome}).',
    'Frameworks':
        'Frameworks',
    'Frameworks deste jogo (instale na ordem da lista)':
        'Frameworks de este juego (instala en el orden de la lista)',
    'Frameworks rodam código dentro do jogo e carregam os mods de script. Por isso:\n1. Só baixa da release mais recente do projeto oficial de cada um no GitHub, por HTTPS.\n2. Só instala se a release publicou o SHA-256 e o download for igual a ele.\n3. Confere que cada DLL do zip é a esperada e que nada cai fora das pastas do framework.\n4. Instala com backup: desinstalar devolve o que havia antes.\nUm framework nunca entra pela aba Mods.':
        'Los frameworks ejecutan código dentro del juego y cargan los mods de script. Por eso:\n1. Solo descarga la release más reciente del proyecto oficial de cada uno en GitHub, por HTTPS.\n2. Solo instala si la release publicó el SHA-256 y la descarga es igual a él.\n3. Verifica que cada DLL del zip sea la esperada y que nada quede fuera de las carpetas del framework.\n4. Instala con respaldo: desinstalar devuelve lo que había antes.\nUn framework nunca entra por la pestaña Mods.',
    'Frameworks sem origem conferida':
        'Frameworks sin origen verificado',
    'Funciona, mas o Mod Manager não conferiu de onde ele veio. Para ter a origem e o SHA-256 conferidos, reinstale pela aba REFramework.':
        'Funciona, pero el Mod Manager no verificó de dónde salió. Para tener el origen y el SHA-256 verificados, reinstálalo desde la pestaña REFramework.',
    'Há mods de script instalados que não vão rodar sem ele.':
        'Hay mods de script instalados que no van a funcionar sin él.',
    'Há uma instalação interrompida em {pasta}, mas a pasta do jogo não existe mais. Nada foi mexido; reinstale o jogo na mesma pasta ou descarte a pendência no Diagnóstico.':
        'Hay una instalación interrumpida en {pasta}, pero la carpeta del juego ya no existe. No se tocó nada; reinstala el juego en la misma carpeta o descarta la instalación pendiente en Diagnóstico.',
    'Idioma':
        'Idioma',
    'Importando {nome}...':
        'Importando {nome}...',
    'Importando {n} mod...':
        'Importando {n} mod...',
    'Importando {n} mods...':
        'Importando {n} mods...',
    'Importar .zip...':
        'Importar .zip...',
    'Importar mod':
        'Importar mod',
    'Importar um mod não mexe no jogo. Você marca os addons, revisa a prévia arquivo por arquivo e só então aplica.':
        'Importar un mod no toca el juego. Marcas los addons, revisas la vista previa archivo por archivo y solo entonces aplicas.',
    'Importação cancelada.':
        'Importación cancelada.',
    'Importação cancelada. Nada deste pacote ficou na biblioteca.':
        'Importación cancelada. No quedó nada de este paquete en la biblioteca.',
    'Importação cancelada. Nada mudou na biblioteca.':
        'Importación cancelada. No cambió nada en la biblioteca.',
    'Importe um .zip (com modinfo.ini ou com as pastas reframework/ e natives/) ou arraste o arquivo para esta janela. Importar não mexe no jogo: só guarda o pacote na biblioteca do Mod Manager.':
        'Importa un .zip (con modinfo.ini o con las carpetas reframework/ y natives/) o arrastra el archivo a esta ventana. Importar no toca el juego: solo guarda el paquete en la biblioteca del Mod Manager.',
    'Importe um .zip com as pastas de mod deste jogo ({pastas}) ou arraste o arquivo para esta janela. Importar não mexe no jogo: só guarda o pacote na biblioteca do Mod Manager.':
        'Importa un .zip con las carpetas de mods de este juego ({pastas}) o arrastra el archivo a esta ventana. Importar no toca el juego: solo guarda el paquete en la biblioteca del Mod Manager.',
    'Importou o pacote {nome} ({n} addon(s)) de {origem} {sha}':
        'Importó el paquete {nome} ({n} addon(s)) desde {origem} {sha}',
    'Importou o pacote {nome} de {origem} (addons: {n}) {sha}':
        'Importó el paquete {nome} desde {origem} (addons: {n}) {sha}',
    'Instalado pelo Mod Manager':
        'Instalado por el Mod Manager',
    'Instalado por fora do Mod Manager':
        'Instalado por fuera del Mod Manager',
    'Instalado, mas o pacote não está mais na biblioteca. Pode desinstalar normalmente.':
        'Instalado, pero el paquete ya no está en la biblioteca. Puedes desinstalarlo normalmente.',
    'Instalados':
        'Instalados',
    'Instalando REFramework...':
        'Instalando REFramework...',
    'Instalar':
        'Instalar',
    'Instalar a versão selecionada':
        'Instalar la versión seleccionada',
    'Instalar agora...':
        'Instalar ahora...',
    'Instalar de um zip...':
        'Instalar desde un zip...',
    'Instalar ou atualizar':
        'Instalar o actualizar',
    'Instalar {nome} {versao} de github.com/{repo}?':
        '¿Instalar {nome} {versao} de github.com/{repo}?',
    'Instalar...':
        'Instalar...',
    'Instalação interrompida desfeita em {jogo}.':
        'Instalación interrumpida deshecha en {jogo}.',
    'Instalação interrompida pendente':
        'Instalación interrumpida pendiente',
    'Instalou o REFramework de um zip escolhido: {arquivo} (SHA-256 {sha})':
        'Instaló REFramework desde un zip elegido: {arquivo} (SHA-256 {sha})',
    'Instalou {nome} {versao}':
        'Instaló {nome} {versao}',
    'Instalou {nome} {versao} (arquivos: {n}, DLL: {dll})':
        'Instaló {nome} {versao} (archivos: {n}, DLL: {dll})',
    'Instalou {nome} {versao} ({n} arquivo(s), {dll} DLL)':
        'Instaló {nome} {versao} ({n} archivo(s), {dll} DLL)',
    'JOGOS':
        'JUEGOS',
    'Jogar':
        'Jugar',
    'Jogo':
        'Juego',
    'Já existe um backup antigo de {arquivo} em {pasta}. Ele não será sobrescrito; confira essa pasta antes de instalar.':
        'Ya existe un respaldo antiguo de {arquivo} en {pasta}. No se va a sobrescribir; revisa esa carpeta antes de instalar.',
    "Já existe um pacote diferente com o mesmo id ('{id}', vindo de {origem}) e com addons instalados. Renomeie o arquivo antes de importar.":
        "Ya existe un paquete diferente con el mismo id ('{id}', de {origem}) y con addons instalados. Cambia el nombre del archivo antes de importar.",
    'Leva para o jogo a versão nova de todos os mods que têm atualização, numa prévia só.':
        'Lleva al juego la versión nueva de todos los mods con actualización, en una sola vista previa.',
    'Liberado em: {lista}':
        'Habilitado en: {lista}',
    'Liberar arquivos soltos':
        'Habilitar archivos sueltos',
    'Lê cada arquivo de mod no jogo e cada original no backup e compara com o SHA-256 da instalação. Não muda nada. Pode demorar em mods grandes.':
        'Lee cada archivo de mod en el juego y cada original en el respaldo y los compara con el SHA-256 de la instalación. No cambia nada. Puede tardar con mods grandes.',
    'Mais':
        'Más',
    'Manter os backups':
        'Conservar los respaldos',
    'Manter os mods e desinstalar':
        'Conservar los mods y desinstalar',
    'Marcar como visto':
        'Marcar como visto',
    'Marcar para instalar':
        'Marcar para instalar',
    'Marcar para remover':
        'Marcar para quitar',
    'Marque os addons e clique em Revisar e aplicar.':
        'Marca los addons y haz clic en Revisar y aplicar.',
    'Minimizar o Mod Manager':
        'Minimizar el Mod Manager',
    'Mod':
        'Mod',
    'Mod em .pak carregando antes de um .pak mais novo':
        'Un mod en .pak se carga antes de un .pak más nuevo',
    'Mod em .pak precisa da pasta do jogo para ser planejado.':
        'Un mod en .pak necesita la carpeta del juego para planificarse.',
    'Modelos':
        'Modelos',
    'Mods':
        'Mods',
    'Mods de script precisam do REFramework. Clique para instalar.':
        'Los mods de script necesitan REFramework. Haz clic para instalar.',
    'Mods instalados precisam de frameworks que não estão no jogo':
        'Hay mods instalados que necesitan frameworks que no están en el juego',
    'Mudanças pendentes':
        'Cambios pendientes',
    'Mudanças pendentes: {i} para instalar ou atualizar, {r} para remover. Nada mudou no jogo ainda.':
        'Cambios pendientes: {i} para instalar o actualizar, {r} para quitar. Todavía no cambió nada en el juego.',
    'Nada foi alterado no jogo ainda. Tudo o que substitui um arquivo original ganha backup e volta ao desinstalar.':
        'Todavía no se cambió nada en el juego. Todo lo que reemplaza un archivo original recibe un respaldo y vuelve al desinstalar.',
    'Nada muda sem prévia':
        'Nada cambia sin vista previa',
    'Nada mudou no jogo. Para levar a versão nova para o jogo, use Atualizar (passa pela prévia).':
        'Nada cambió en el juego. Para llevar la versión nueva al juego, usa Actualizar (pasa por la vista previa).',
    'Nada para mudar.':
        'Nada que cambiar.',
    'Necessário para mods de script (Lua). Instale pela aba REFramework.':
        'Necesario para mods de script (Lua). Instálalo desde la pestaña REFramework.',
    'Nenhum erro no log (ou o jogo ainda não rodou com o REFramework).':
        'No hay errores en el log (o el juego todavía no se ejecutó con REFramework).',
    'Nenhum jogo encontrado':
        'No se encontraron juegos',
    "Nenhum jogo encontrado. Use 'Adicionar pasta...'.":
        "No se encontraron juegos. Usa 'Agregar carpeta...'.",
    'Nenhum jogo selecionado':
        'Ningún juego seleccionado',
    'Nenhum jogo suportado em {pasta} (procurei {lista}).':
        'No hay ningún juego compatible en {pasta} (busqué {lista}).',
    'Nenhum mod de outro gerenciador no jogo':
        'No hay mods de otros gestores en el juego',
    'Nenhum mod importado para este jogo':
        'No hay mods importados para este juego',
    'Nenhum perfil salvo':
        'No hay perfiles guardados',
    'Nenhum problema: {n} verificação passou':
        'Ningún problema: {n} verificación aprobada',
    'Nenhum problema: {n} verificações passaram':
        'Ningún problema: {n} verificaciones aprobadas',
    'Nenhuma conexão feita nesta sessão.':
        'No se hizo ninguna conexión en esta sesión.',
    'Nenhuma versão do REFramework para este jogo nas releases oficiais.':
        'No hay ninguna versión de REFramework para este juego en las releases oficiales.',
    'Nome do perfil:':
        'Nombre del perfil:',
    'Novidades do mod':
        'Novedades del mod',
    'Novo perfil':
        'Perfil nuevo',
    'Não achei o re_chunk_000.pak na pasta do jogo, então não dá para instalar mod em .pak. Confira a pasta do jogo nas Configurações.':
        'No encontré re_chunk_000.pak en la carpeta del juego, así que no se pueden instalar mods en .pak. Revisa la carpeta del juego en Configuración.',
    'Não aplicado:':
        'No aplicado:',
    'Não deu certo':
        'Algo salió mal',
    'Não deu para consultar o GitHub agora: {erro}':
        'No se pudo consultar GitHub ahora: {erro}',
    "Não deu para restaurar tudo:\n{falhas}\n\nSe o jogo estiver aberto, feche e tente de novo. Se mantiver os backups, a pasta de dados do Mod Manager fica no PC: instale o app de novo quando quiser e use 'Restaurar jogo original'.":
        "No se pudo restaurar todo:\n{falhas}\n\nSi el juego está abierto, ciérralo e inténtalo de nuevo. Si conservas los respaldos, la carpeta de datos del Mod Manager se queda en la PC: instala la app de nuevo cuando quieras y usa 'Restaurar juego original'.",
    'Não foi possível abrir {nome}: {erro}':
        'No se pudo abrir {nome}: {erro}',
    'Não há espaço livre para extrair este pacote ({mb} MB).':
        'No hay espacio libre para extraer este paquete ({mb} MB).',
    'Não há instalação pendente.':
        'No hay ninguna instalación pendiente.',
    'Não importados (os outros não foram afetados):':
        'No importados (los demás no se vieron afectados):',
    'Não instalado':
        'No instalado',
    'Não instalados':
        'No instalados',
    'Não reconheci o pacote: falta o modinfo.ini e não achei as pastas reframework/ nem natives/. O que tem nele: {achado}':
        'No reconocí el paquete: falta el modinfo.ini y no encontré las carpetas reframework/ ni natives/. Lo que contiene: {achado}',
    'Não reconheci o pacote: não achei as pastas de mod deste jogo ({pastas}). O que tem nele: {achado}':
        'No reconocí el paquete: no encontré las carpetas de mods de este juego ({pastas}). Lo que contiene: {achado}',
    'O BestaFera Mod Manager já está aberto.':
        'BestaFera Mod Manager ya está abierto.',
    'O Mod Manager procura seus jogos na Steam, no Game Pass, na Epic e no GOG. Se não achar, você indica a pasta.':
        'El Mod Manager busca tus juegos en Steam, Game Pass, Epic y GOG. Si no encuentra alguno, tú indicas la carpeta.',
    'O Mod Manager vai fechar e abrir o desinstalador do Windows. Lá você escolhe se devolve os jogos ao original ou mantém os mods instalados. Continuar?':
        'El Mod Manager se va a cerrar y abrirá el desinstalador de Windows. Ahí eliges si devuelves los juegos al original o mantienes los mods instalados. ¿Continuar?',
    'O SHA-256 deste zip não bate com nenhuma release oficial recente.':
        'El SHA-256 de este zip no coincide con ninguna release oficial reciente.',
    'O SHA-256 do arquivo baixado não confere com o publicado no GitHub. Nada foi instalado.':
        'El SHA-256 del archivo descargado no coincide con el publicado en GitHub. No se instaló nada.',
    'O SHA-256 do instalador não bate com o SHA256SUMS.txt da release. Atualização cancelada.':
        'El SHA-256 del instalador no coincide con el SHA256SUMS.txt de la release. Actualización cancelada.',
    'O Windows bloqueou a escrita em {pasta}. Feche o jogo e confira se a pasta permite escrita (veja a aba Diagnóstico).':
        'Windows bloqueó la escritura en {pasta}. Cierra el juego y revisa que la carpeta permita escritura (mira la pestaña Diagnóstico).',
    'O Windows bloqueou a remoção de {arquivo}. Feche o jogo e tente de novo.':
        'Windows bloqueó la eliminación de {arquivo}. Cierra el juego e inténtalo de nuevo.',
    "O Windows não deixa gravar em {pasta}. No Game Pass, use a pasta 'Content' de um jogo instalado em XboxGames e confira as permissões da pasta.":
        "Windows no permite escribir en {pasta}. En Game Pass, usa la carpeta 'Content' de un juego instalado en XboxGames y revisa los permisos de la carpeta.",
    'O Windows não deixa ler o executável (comum no Game Pass): comparado pelo tamanho e pela data.':
        'Windows no permite leer el ejecutable (común en Game Pass): se compara por tamaño y fecha.',
    "O addon '{nome}' tem arquivos repetidos para o mesmo destino: {lista}":
        "El addon '{nome}' tiene archivos repetidos para el mismo destino: {lista}",
    "O addon em '{pasta}' não tem arquivos.":
        "El addon en '{pasta}' no tiene archivos.",
    'O addon não está instalado: {chave}':
        'El addon no está instalado: {chave}',
    'O antivírus do Windows bloqueou o {arquivo} logo depois do download, então nada foi instalado.\n\nEle veio da release oficial em github.com/{repo}. SHA-256 publicado: {sha}\n\n{nome} coloca código dentro do jogo, e antivírus às vezes marcam isso como ameaça por engano. Se você confia no projeto, permita o arquivo em Segurança do Windows > Proteção contra vírus e ameaças > Histórico de proteção e tente de novo. Se não, deixe bloqueado.':
        'El antivirus de Windows bloqueó {arquivo} justo después de la descarga, así que no se instaló nada.\n\nVino de la release oficial en github.com/{repo}. SHA-256 publicado: {sha}\n\n{nome} pone código dentro del juego, y a veces los antivirus lo marcan como amenaza por error. Si confías en el proyecto, permite el archivo en Seguridad de Windows > Protección antivirus y contra amenazas > Historial de protección e inténtalo de nuevo. Si no, déjalo bloqueado.',
    'O appxmanifest.xml do jogo está incompleto.':
        'El appxmanifest.xml del juego está incompleto.',
    'O appxmanifest.xml do jogo tem um identificador inesperado; o jogo não foi aberto.':
        'El appxmanifest.xml del juego tiene un identificador inesperado; el juego no se abrió.',
    'O arquivo baixado não tem o tamanho publicado no GitHub. Nada foi instalado.':
        'El archivo descargado no tiene el tamaño publicado en GitHub. No se instaló nada.',
    'O arquivo passou do tamanho esperado. Download cancelado.':
        'El archivo pasó del tamaño esperado. Descarga cancelada.',
    'O arquivo é maior que o esperado ({mb} MB). Download cancelado.':
        'El archivo es más grande de lo esperado ({mb} MB). Descarga cancelada.',
    'O backup de {arquivo} não conferiu. Nada foi instalado.':
        'El respaldo de {arquivo} no coincidió. No se instaló nada.',
    'O dinput8.dll instalado não é igual a uma release oficial conferida (ou foi trocado depois). Para ter a origem e o SHA-256 conferidos, instale pela lista da aba REFramework.':
        'El dinput8.dll instalado no es igual a una release oficial verificada (o fue reemplazado después). Para tener el origen y el SHA-256 verificados, instálalo desde la lista de la pestaña REFramework.',
    'O instalador ({mb} MB) é baixado do GitHub e só abre se a assinatura do mantenedor e o SHA-256 conferirem. O Mod Manager fecha, atualiza e abre de novo sozinho. Mods, backups e configurações continuam como estão.':
        'El instalador ({mb} MB) se descarga de GitHub y solo se abre si la firma del mantenedor y el SHA-256 coinciden. El Mod Manager se cierra, se actualiza y se abre de nuevo solo. Los mods, respaldos y configuraciones quedan como están.',
    'O instalador baixado não confere com o SHA-256 publicado. Ele foi apagado e nada foi instalado.':
        'El instalador descargado no coincide con el SHA-256 publicado. Se borró y no se instaló nada.',
    'O instalador mudou depois do download. Nada foi instalado; tente atualizar de novo.':
        'El instalador cambió después de la descarga. No se instaló nada; intenta actualizar de nuevo.',
    'O jogo está na mesma versão da última checagem':
        'El juego está en la misma versión que en la última revisión',
    'O jogo foi atualizado':
        'El juego se actualizó',
    'O jogo já tem .pak de patch demais (até {n}).':
        'El juego ya tiene demasiados .pak de parche (hasta {n}).',
    "O nome deste arquivo ('{id}') é reservado para os frameworks. Renomeie antes de importar.":
        "El nombre de este archivo ('{id}') está reservado para los frameworks. Cámbialo antes de importar.",
    'O pacote mudou depois da prévia. Abra a prévia de novo.':
        'El paquete cambió después de la vista previa. Abre la vista previa de nuevo.',
    'O pacote mudou durante a instalação ({arquivo}). Nada foi instalado.':
        'El paquete cambió durante la instalación ({arquivo}). No se instaló nada.',
    'O pacote tem dois addons com o mesmo nome de pasta.':
        'El paquete tiene dos addons con el mismo nombre de carpeta.',
    'O que acontece':
        'Qué pasa',
    'O que o Mod Manager fez':
        'Lo que hizo el Mod Manager',
    'O servidor respondeu com erro {codigo}. Tente de novo mais tarde.':
        'El servidor respondió con el error {codigo}. Inténtalo de nuevo más tarde.',
    'O zip do {framework} não tem {lista}. Nada foi instalado.':
        'El zip de {framework} no tiene {lista}. No se instaló nada.',
    'O zip do {framework} tem arquivos fora do esperado: {lista}. Nada foi instalado.':
        'El zip de {framework} tiene archivos inesperados: {lista}. No se instaló nada.',
    'O zip do {framework} tem um link. Nada foi instalado.':
        'El zip de {framework} tiene un enlace. No se instaló nada.',
    'O zip extraído passaria de {gb} GB. Isso não parece um mod.':
        'El zip extraído pasaría de {gb} GB. Esto no parece un mod.',
    'O zip tem arquivos demais ({n}). Isso não parece um mod.':
        'El zip tiene demasiados archivos ({n}). Esto no parece un mod.',
    'O zip tem arquivos repetidos que só mudam maiúsculas e minúsculas: {lista}':
        'El zip tiene archivos repetidos que solo cambian en mayúsculas y minúsculas: {lista}',
    'Original danificado no backup':
        'Original dañado en el respaldo',
    'Original sumiu do backup':
        'El original falta en el respaldo',
    'Os arquivos de código destes frameworks mudaram depois que o Mod Manager os conferiu: {lista}. Reinstale pela aba Frameworks.':
        'Los archivos de código de estos frameworks cambiaron después de que el Mod Manager los verificó: {lista}. Reinstálalos desde la pestaña Frameworks.',
    'Os arquivos instalados por fora vão para o backup e voltam se você desinstalar por aqui.':
        'Los archivos instalados por fuera van a la respaldo y vuelven si desinstalas desde aquí.',
    'Outros':
        'Otros',
    'Outros jogos':
        'Otros juegos',
    'Pacote recusado por segurança: tem programas ou scripts do Windows, ou arquivos que iriam soltos na raiz do jogo: {lista}':
        'Paquete rechazado por seguridad: tiene programas o scripts de Windows, o archivos que quedarían sueltos en la raíz del juego: {lista}',
    'Pacote recusado: tem arquivos fora das pastas de mod deste jogo ({pastas}): {lista}':
        'Paquete rechazado: tiene archivos fuera de las carpetas de mods de este juego ({pastas}): {lista}',
    'Pacote sem uso é um mod importado que não tem nada instalado em nenhum jogo. Os backups nunca são apagados por aqui: eles guardam os arquivos originais dos seus jogos.':
        'Un paquete sin uso es un mod importado que no tiene nada instalado en ningún juego. Los respaldos nunca se borran desde aquí: guardan los archivos originales de tus juegos.',
    'Pacotes de mod (*.zip)':
        'Paquetes de mod (*.zip)',
    'Pacotes sem uso: {n} ({tamanho}).':
        'Paquetes sin uso: {n} ({tamanho}).',
    'Para a importação sem deixar nada pela metade':
        'Detiene la importación sin dejar nada a medias',
    'Para jogos em outra pasta ou de outra loja.':
        'Para juegos en otra carpeta o de otra tienda.',
    'Para quem já baixou. O Mod Manager compara o hash com as releases oficiais antes de instalar.':
        'Para quien ya lo descargó. El Mod Manager compara el hash con las releases oficiales antes de instalar.',
    'Pasta do jogo (no Game Pass, a pasta do jogo ou a Content)':
        'Carpeta del juego (en Game Pass, la carpeta del juego o la Content)',
    'Pasta manual':
        'Carpeta manual',
    'Pasta...':
        'Carpeta...',
    'Pendência descartada sem mexer no jogo. Diário e backups guardados em {pasta}':
        'Instalación pendiente descartada sin tocar el juego. Diario y respaldos guardados en {pasta}',
    "Perfil '{nome}' salvo.":
        "Perfil '{nome}' guardado.",
    'Perfil não encontrado: {nome}':
        'Perfil no encontrado: {nome}',
    'Perfis':
        'Perfiles',
    'Precisa também de: {lista}':
        'También necesita: {lista}',
    'Preparando a prévia...':
        'Preparando la vista previa...',
    'Preparando...':
        'Preparando...',
    'Privacidade e transparência':
        'Privacidad y transparencia',
    'Procura jogos suportados na Steam, no Game Pass, na Epic e no GOG.':
        'Busca juegos compatibles en Steam, Game Pass, Epic y GOG.',
    'Procurando jogos...':
        'Buscando juegos...',
    'Procurar jogos':
        'Buscar juegos',
    'Progresso':
        'Progreso',
    'Pronto':
        'Listo',
    'Provavelmente uma atualização do jogo apagou. Reinstale os addons afetados: {lista}':
        'Probablemente una actualización del juego los borró. Reinstala los addons afectados: {lista}',
    'Página de releases':
        'Página de releases',
    'Quando':
        'Cuándo',
    'Quando o botão Jogar abrir o jogo:':
        'Cuando el botón Jugar abre el juego:',
    'REFramework':
        'REFramework',
    'REFramework instalado e conferido':
        'REFramework instalado y verificado',
    'REFramework instalado e conferido. Abra o jogo e aperte Insert para ver o menu dele.':
        'REFramework instalado y verificado. Abre el juego y presiona Insert para ver su menú.',
    'REFramework instalado por fora do Mod Manager':
        'REFramework instalado por fuera del Mod Manager',
    'REFramework instalado. Clique para ver detalhes.':
        'REFramework instalado. Haz clic para ver detalles.',
    'REFramework não instalado':
        'REFramework no instalado',
    'REFramework sem origem conferida':
        'REFramework con origen sin verificar',
    'Recuperação':
        'Recuperación',
    'Registro esquecido. Os arquivos do jogo não foram mexidos.':
        'Registro olvidado. Los archivos del juego no se tocaron.',
    'Registro esquecido. Os arquivos do jogo não foram mexidos; os originais guardados estão em {pasta}':
        'Registro olvidado. Los archivos del juego no se tocaron; los originales guardados están en {pasta}',
    'Registro local de tudo que o Mod Manager fez nos seus jogos, com hash dos arquivos de origem. Fica só no seu PC.':
        'Registro local de todo lo que el Mod Manager hizo en tus juegos, con el hash de los archivos de origen. Se queda solo en tu PC.',
    'Reinstalar {n} mod afetado? Você vê a prévia antes de qualquer arquivo mudar.':
        '¿Reinstalar {n} mod afectado? Verás la vista previa antes de que cambie cualquier archivo.',
    'Reinstalar {n} mods afetados? Você vê a prévia antes de qualquer arquivo mudar.':
        '¿Reinstalar {n} mods afectados? Verás la vista previa antes de que cambie cualquier archivo.',
    'Remove tudo que o Mod Manager instalou neste jogo e devolve os arquivos originais.':
        'Quita todo lo que el Mod Manager instaló en este juego y devuelve los archivos originales.',
    'Removendo pacote...':
        'Quitando paquete...',
    'Remover':
        'Quitar',
    'Removeu o pacote {pacote} da biblioteca':
        'Quitó el paquete {pacote} de la biblioteca',
    'Resposta grande demais de {host}.':
        'Respuesta demasiado grande de {host}.',
    'Restaurando os jogos. Não feche esta janela...':
        'Restaurando los juegos. No cierres esta ventana...',
    'Restaurar devolve os arquivos originais de cada jogo e tira tudo o que o Mod Manager instalou (mods e ferramentas como o REFramework). Depois disso, nada do Mod Manager fica no seu PC.\n\nSe mantiver os mods, eles continuam funcionando, mas os backups dos arquivos originais são apagados junto com o app. Para voltar um jogo ao original depois, só verificando os arquivos dele na loja (Steam, app Xbox, Epic ou GOG).':
        'Restaurar devuelve los archivos originales de cada juego y quita todo lo que instaló el Mod Manager (mods y herramientas como REFramework). Después de eso, no queda nada del Mod Manager en tu PC.\n\nSi conservas los mods, siguen funcionando, pero los respaldos de los archivos originales se borran junto con la app. Para devolver un juego al original después, solo verificando sus archivos en la tienda (Steam, app Xbox, Epic o GOG).',
    'Restaurar jogo original...':
        'Restaurar juego original...',
    'Restaurar os jogos e desinstalar':
        'Restaurar los juegos y desinstalar',
    'Revisar e aplicar...':
        'Revisar y aplicar...',
    'Revisar mudanças':
        'Revisar cambios',
    'Revise antes de aplicar':
        'Revisa antes de aplicar',
    'Revisão: {r}':
        'Revisión: {r}',
    'Roda mods em Lua e abre um console dentro do jogo.':
        'Ejecuta mods en Lua y abre una consola dentro del juego.',
    'Rosa':
        'Rosa',
    'Roxo':
        'Morado',
    'SHA-256 publicado: {h}':
        'SHA-256 publicado: {h}',
    'Salvando perfil...':
        'Guardando perfil...',
    'Salvando...':
        'Guardando...',
    'Salvar o que está instalado agora...':
        'Guardar lo que está instalado ahora...',
    'Salvou o perfil {nome}':
        'Guardó el perfil {nome}',
    'Scripts':
        'Scripts',
    'Scripts que merecem atenção':
        'Scripts que merecen atención',
    'Selecione um mod':
        'Selecciona un mod',
    'Sem conexão com {host}. Confira a internet.':
        'Sin conexión con {host}. Revisa tu internet.',
    'Sem internet: não deu para comparar o zip com as releases oficiais.':
        'Sin internet: no se pudo comparar el zip con las releases oficiales.',
    'Sem telemetria':
        'Sin telemetría',
    'Seus jogos ainda têm coisas instaladas pelo Mod Manager':
        'Tus juegos todavía tienen cosas instaladas por el Mod Manager',
    'Sobre':
        'Acerca de',
    'Sons':
        'Sonidos',
    'Substitui o dinput8.dll':
        'Reemplaza el dinput8.dll',
    'Substitui {n} arquivo de outro mod':
        'Reemplaza {n} archivo de otro mod',
    'Substitui {n} arquivos de outro mod':
        'Reemplaza {n} archivos de otro mod',
    'Sumiram do jogo':
        'Faltan en el juego',
    'Suspenso por enquanto: o Windows Defender e alguns antivírus acusam a versão 1.39.2 e os mantenedores ainda não responderam. Volta quando houver resposta.':
        'Suspendido por ahora: Windows Defender y algunos antivirus marcan la versión 1.39.2 y los mantenedores todavía no respondieron. Vuelve cuando haya respuesta.',
    'Tamanho':
        'Tamaño',
    'Tamanho da interface':
        'Tamaño de la interfaz',
    'Tentar de novo':
        'Intentar de nuevo',
    'Textos':
        'Textos',
    'Texturas':
        'Texturas',
    'Tipo':
        'Tipo',
    'Tira do jogo todos os mods instalados pelo Mod Manager. O REFramework fica (ele tem aba própria).':
        'Quita del juego todos los mods instalados por el Mod Manager. REFramework se queda (tiene su propia pestaña).',
    'Tira do jogo todos os mods instalados pelo Mod Manager. Os frameworks ficam (eles têm aba própria).':
        'Quita del juego todos los mods instalados por el Mod Manager. Los frameworks se quedan (tienen su propia pestaña).',
    'Tirar da lista':
        'Quitar de la lista',
    'Tirar da lista...':
        'Quitar de la lista...',
    "Tirar o pacote '{pacote}' da biblioteca? O jogo não é alterado; para usar de novo, importe o arquivo outra vez.":
        "¿Quitar el paquete '{pacote}' de la biblioteca? El juego no cambia; para usarlo de nuevo, importa el archivo otra vez.",
    'Tirar o pacote da biblioteca...':
        'Quitar el paquete de la biblioteca...',
    "Tirar {jogo} da lista? O jogo não é alterado; 'Procurar jogos' acha ele de novo.":
        "¿Quitar {jogo} de la lista? El juego no cambia; 'Buscar juegos' lo encuentra de nuevo.",
    "Todo arquivo original substituído ganha backup. Desinstalar devolve o original, e 'Restaurar jogo original' desfaz tudo de uma vez.":
        "Cada archivo original que se reemplaza recibe un respaldo. Desinstalar devuelve el original, y 'Restaurar juego original' deshace todo de una vez.",
    'Todos':
        'Todos',
    'Todos ({n})':
        'Todos ({n})',
    'Tudo certo, conferido pelo SHA-256. Arquivos de mod: {arquivos}. Originais no backup: {backups}.':
        'Todo bien, verificado por SHA-256. Archivos de mod: {arquivos}. Originales en el respaldo: {backups}.',
    'Turquesa':
        'Turquesa',
    'Um arquivo do pacote sumiu da biblioteca: {arquivo}. Importe o pacote de novo.':
        'Un archivo del paquete desapareció de la biblioteca: {arquivo}. Importa el paquete de nuevo.',
    "Um original perdido no backup não volta reinstalando o mod. Antes de desinstalar esse mod, use 'Verificar arquivos' na loja do jogo (Steam, Xbox, Epic ou GOG).":
        "Un original perdido en el respaldo no vuelve reinstalando el mod. Antes de desinstalar ese mod, usa 'Verificar archivos' en la tienda del juego (Steam, Xbox, Epic o GOG).",
    'Um perfil guarda quais addons estão instalados (por exemplo "zoeira" e "jogo limpo"). Aplicar um perfil mostra a prévia e então troca tudo de uma vez. O REFramework nunca entra em perfil.':
        'Un perfil guarda qué addons están instalados (por ejemplo "caos" y "juego limpio"). Aplicar un perfil muestra la vista previa y luego cambia todo de una vez. REFramework nunca entra en un perfil.',
    'Um perfil guarda quais addons estão instalados (por exemplo "zoeira" e "jogo limpo"). Aplicar um perfil mostra a prévia e então troca tudo de uma vez. Os frameworks nunca entram em perfil.':
        'Un perfil guarda qué addons están instalados (por ejemplo "caos" y "juego limpio"). Aplicar un perfil muestra la vista previa y luego cambia todo de una vez. Los frameworks nunca entran en un perfil.',
    'Uma instalação anterior ficou pela metade e não deu para desfazer tudo ({detalhes}). Feche o jogo e tente de novo.':
        'Una instalación anterior quedó a medias y no se pudo deshacer todo ({detalhes}). Cierra el juego e inténtalo de nuevo.',
    "Uma instalação ficou pela metade e não pôde ser desfeita sozinha. Feche o jogo e tente instalar ou desinstalar algo (o Mod Manager tenta desfazer antes). Se continuar, 'Corrigir' descarta a pendência SEM mexer no jogo e guarda o diário e os backups.":
        "Una instalación quedó a medias y no se pudo deshacer sola. Cierra el juego e intenta instalar o desinstalar algo (el Mod Manager intenta deshacerla antes). Si sigue igual, 'Corregir' descarta la instalación pendiente SIN tocar el juego y guarda el diario y los respaldos.",
    'Usa ferramentas de terceiros, como o REFramework de praydog (licença MIT), e o Qt for Python (PySide6, licença LGPL). Não é afiliado a nenhuma empresa de jogos.':
        'Usa herramientas de terceros, como REFramework de praydog (licencia MIT), y Qt for Python (PySide6, licencia LGPL). No está afiliado a ninguna empresa de juegos.',
    "Use só se desinstalar não funciona.\n\nO Mod Manager vai parar de controlar '{nome}'. Os arquivos ficam no jogo como estão e os backups vão para a pasta 'alterados'.":
        "Úsalo solo si desinstalar no funciona.\n\nEl Mod Manager va a dejar de controlar '{nome}'. Los archivos se quedan en el juego como están y los respaldos van a la carpeta 'alterados'.",
    'Vale ao abrir o Mod Manager de novo.':
        'Se aplica al abrir el Mod Manager de nuevo.',
    'Ver no GitHub':
        'Ver en GitHub',
    'Ver o projeto oficial no GitHub':
        'Ver el proyecto oficial en GitHub',
    'Ver prévia':
        'Ver vista previa',
    'Verificando...':
        'Verificando...',
    'Verificar agora':
        'Verificar ahora',
    'Verificar de novo':
        'Verificar de nuevo',
    'Versão':
        'Versión',
    'Versão instalada. Clique para verificar se há uma nova.':
        'Versión instalada. Haz clic para ver si hay una nueva.',
    "Versão nova de '{nome}' (substituiu {anterior} na biblioteca).":
        "Versión nueva de '{nome}' (reemplazó a {anterior} en la biblioteca).",
    'Versão nova registrada.':
        'Versión nueva registrada.',
    'Versão nova: {nova}':
        'Versión nueva: {nova}',
    'Versões novas na biblioteca:':
        'Versiones nuevas en la biblioteca:',
    'Versões oficiais disponíveis':
        'Versiones oficiales disponibles',
    'Vieram de outro gerenciador de mods ou foram copiados à mão: {lista}. O Mod Manager não mexe neles. Se um mod daqui precisar substituir um deles, ele vai para o backup e volta ao desinstalar. Para evitar confusão, desinstale-os pelo gerenciador que os instalou.':
        'Vinieron de otro gestor de mods o se copiaron a mano: {lista}. El Mod Manager no los toca. Si un mod de aquí necesita reemplazar uno de ellos, va al respaldo y vuelve al desinstalar. Para evitar confusiones, desinstálalos con el gestor que los instaló.',
    'Você está na versão mais recente.':
        'Tienes la versión más reciente.',
    'Você está na v{atual}. Novidades desta versão:':
        'Estás en la v{atual}. Novedades de esta versión:',
    'Volta os mods para como estavam antes do último Aplicar, com prévia. Guarda os 10 últimos.':
        'Devuelve los mods a como estaban antes del último Aplicar, con vista previa. Guarda los 10 últimos.',
    'Voltar para como estava em {quando}: {i} para instalar e {r} para desinstalar.':
        'Volver a como estaba el {quando}: {i} para instalar y {r} para desinstalar.',
    'Zip do REFramework':
        'Zip de REFramework',
    'a unidade {unidade} não está conectada':
        'la unidad {unidade} no está conectada',
    'addon de {base}':
        'addon de {base}',
    'ainda há arquivos instalados':
        'todavía hay archivos instalados',
    'appxmanifest.xml não encontrado em {pasta}':
        'appxmanifest.xml no encontrado en {pasta}',
    'arquivo novo':
        'archivo nuevo',
    'arquivos novos':
        'archivos nuevos',
    'atualização disponível':
        'actualización disponible',
    'cita programas do Windows usados por vírus (PowerShell, cmd...)':
        'menciona programas de Windows usados por virus (PowerShell, cmd...)',
    'conferido':
        'verificado',
    'conferido com o publicado':
        'coincide con el publicado',
    'dados':
        'datos',
    'específico deste jogo (release antiga)':
        'específico de este juego (release antigua)',
    'estável':
        'estable',
    'instalado':
        'instalado',
    'instalado e conferido':
        'instalado y verificado',
    'instalado por fora do Mod Manager (origem não conferida)':
        'instalado por fuera del Mod Manager (origen no verificado)',
    'instalado, mas o código mudou depois da conferência':
        'instalado, pero el código cambió después de la verificación',
    'instalado, pacote removido':
        'instalado, paquete quitado',
    'necessário para mods de script':
        'necesario para mods de script',
    'não instalado':
        'no instalado',
    'não será aplicado':
        'no se aplicará',
    'origem não conferida':
        'origen sin verificar',
    'para instalar ou atualizar':
        'para instalar o actualizar',
    'para remover':
        'para quitar',
    'pode abrir programas do Windows':
        'puede abrir programas de Windows',
    'pode apagar ou renomear arquivos':
        'puede borrar o renombrar archivos',
    'pode carregar DLL':
        'puede cargar una DLL',
    'por {autor}':
        'por {autor}',
    'sai do jogo (o original volta, se havia)':
        'sale del juego (el original vuelve, si había)',
    'script Lua':
        'script Lua',
    'script grande demais para conferir':
        'script demasiado grande para revisar',
    'sem REFramework':
        'sin REFramework',
    'sem SHA-256 publicado nesta release':
        'sin SHA-256 publicado en esta release',
    'sem hash publicado':
        'sin hash publicado',
    'será atualizado':
        'se actualizará',
    'será instalado':
        'se instalará',
    'será removido':
        'se quitará',
    'substitui o original (vai para o backup)':
        'reemplaza el original (va al respaldo)',
    'substitui um arquivo de outro mod (vai para o backup e volta ao desinstalar)':
        'reemplaza un archivo de otro mod (va al respaldo y vuelve al desinstalar)',
    'tem código escondido (ofuscado)':
        'tiene código oculto (ofuscado)',
    'um jogo da RE Engine (Resident Evil, Monster Hunter...)':
        'un juego de RE Engine (Resident Evil, Monster Hunter...)',
    'um jogo da Unreal Engine':
        'un juego de Unreal Engine',
    'universal, para todos os jogos':
        'universal, para todos los juegos',
    'vão para o backup':
        'van al respaldo',
    '{arquivo} apareceu no jogo agora há pouco. Nada foi instalado.':
        '{arquivo} apareció en el juego hace un momento. No se instaló nada.',
    '{arquivo} foi alterado depois da instalação (edição ou atualização do jogo) e foi mantido. O original antigo está em {pasta}':
        '{arquivo} se modificó después de la instalación (edición o actualización del juego) y se conservó. El original antiguo está en {pasta}',
    '{arquivo} foi alterado por fora (talvez por uma atualização do jogo) e foi mantido no jogo.':
        '{arquivo} se modificó por fuera (quizá por una actualización del juego) y se conservó en el juego.',
    '{arquivo} não estava mais no jogo e o original antigo não foi devolvido. Ele está em {pasta}':
        '{arquivo} ya no estaba en el juego y el original antiguo no se devolvió. Está en {pasta}',
    '{arquivo} tinha sido alterado por fora; cópia guardada em {pasta}':
        '{arquivo} se había modificado por fuera; copia guardada en {pasta}',
    "{arquivo}: o backup do original está corrompido; o arquivo foi mantido no jogo. Use 'Verificar arquivos' da loja do jogo para recuperar o original.":
        "{arquivo}: el respaldo del original está dañado; el archivo se conservó en el juego. Usa 'Verificar archivos' en la tienda del juego para recuperar el original.",
    '{arquivo}: o backup do original não foi encontrado; o arquivo foi mantido no jogo.':
        '{arquivo}: no se encontró el respaldo del original; el archivo se conservó en el juego.',
    '{arquivo}: o original não confere com o backup; nada foi sobrescrito':
        '{arquivo}: el original no coincide con el respaldo; no se sobrescribió nada',
    '{erro}\n\nOs detalhes estão no log (Configurações > Abrir logs).':
        '{erro}\n\nLos detalles están en el log (Configuración > Abrir logs).',
    '{erro}. Não deu para desfazer tudo agora ({detalhes}); o Mod Manager tenta de novo na próxima operação.':
        '{erro}. No se pudo deshacer todo ahora ({detalhes}); el Mod Manager lo intenta de nuevo en la próxima operación.',
    '{id} não é um framework de {jogo}.':
        '{id} no es un framework de {jogo}.',
    '{lista} ficou antes de um .pak que não é do Mod Manager (provavelmente uma atualização do jogo). O jogo carrega o mais novo por cima, então o mod pode funcionar só em parte. Reinstale o mod: ele volta com o próximo número livre.':
        '{lista} quedó antes de un .pak que no es del Mod Manager (probablemente una actualización del juego). El juego carga el más nuevo encima, así que el mod puede funcionar solo en parte. Reinstala el mod: vuelve con el siguiente número libre.',
    '{lista}. Isso é só um sinal: há usos legítimos, e um script pode esconder o que faz. Na dúvida, pergunte ao autor.':
        '{lista}. Esto es solo una señal: hay usos legítimos, y un script puede esconder lo que hace. Si tienes dudas, pregúntale al autor.',
    '{nome}   ·   {n} addon':
        '{nome}   ·   {n} addon',
    '{nome}   ·   {n} addons':
        '{nome}   ·   {n} addons',
    '{nome} ({atual} de {total})':
        '{nome} ({atual} de {total})',
    '{nome} estava entrando e não ficou na biblioteca.':
        '{nome} se estaba importando y no quedó en la biblioteca.',
    '{nome} importado. Marque os addons e clique em Revisar e aplicar.':
        '{nome} importado. Marca los addons y haz clic en Revisar y aplicar.',
    '{nome} instalado e conferido.':
        '{nome} instalado y verificado.',
    '{nome} não foi instalado pelo Mod Manager.':
        '{nome} no fue instalado por el Mod Manager.',
    '{nome} não é o zip oficial do {framework}.':
        '{nome} no es el zip oficial de {framework}.',
    '{nome} não é um REFramework oficial para {jogo}.':
        '{nome} no es un REFramework oficial para {jogo}.',
    '{nome}: versão nova na biblioteca.':
        '{nome}: versión nueva en la biblioteca.',
    '{nome}: {motivo}':
        '{nome}: {motivo}',
    '{n} DLL':
        '{n} DLL',
    '{n} arquivo':
        '{n} archivo',
    '{n} arquivo de mod instalado por fora do Mod Manager':
        '{n} archivo de mod instalado por fuera del Mod Manager',
    '{n} arquivo de mod sumiu':
        'Falta {n} archivo de mod',
    '{n} arquivo sai do jogo, e o original que ele substituiu volta do backup.':
        '{n} archivo sale del juego, y el original que reemplazó vuelve del respaldo.',
    '{n} arquivo, {tamanho}':
        '{n} archivo, {tamanho}',
    '{n} arquivos':
        '{n} archivos',
    '{n} arquivos de mod instalados por fora do Mod Manager':
        '{n} archivos de mod instalados por fuera del Mod Manager',
    '{n} arquivos de mod sumiram':
        'Faltan {n} archivos de mod',
    '{n} arquivos saem do jogo, e os originais que eles substituíram voltam do backup.':
        '{n} archivos salen del juego, y los originales que reemplazaron vuelven del respaldo.',
    '{n} arquivos, {tamanho}':
        '{n} archivos, {tamanho}',
    '{n} item(ns) não podem ser aplicados':
        '{n} elemento(s) no se pueden aplicar',
    '{n} jogo encontrado.':
        '{n} juego encontrado.',
    '{n} jogos encontrados.':
        '{n} juegos encontrados.',
    '{n} mod':
        '{n} mod',
    '{n} mod e o REFramework':
        '{n} mod y REFramework',
    '{n} mod nem começou.':
        '{n} mod ni empezó.',
    '{n} mods':
        '{n} mods',
    '{n} mods e o REFramework':
        '{n} mods y REFramework',
    '{n} mods nem começaram.':
        '{n} mods ni empezaron.',
    '{n} mudança aplicada.':
        '{n} cambio aplicado.',
    '{n} mudanças aplicadas.':
        '{n} cambios aplicados.',
    '{n} pacote apagado, {tamanho} liberados.':
        '{n} paquete borrado, {tamanho} liberados.',
    '{n} pacotes apagados, {tamanho} liberados.':
        '{n} paquetes borrados, {tamanho} liberados.',
    '{n} script Lua':
        '{n} script Lua',
    '{n} scripts Lua':
        '{n} scripts Lua',
    '{n} verificação passou':
        '{n} verificación aprobada',
    '{n} verificações passaram':
        '{n} verificaciones aprobadas',
    '{ok} de {total} mod importado.':
        '{ok} de {total} mod importado.',
    '{ok} de {total} mods importados.':
        '{ok} de {total} mods importados.',
    '{opcao} está false em {arquivo}: os mods em natives/ não carregam.':
        '{opcao} está en false en {arquivo}: los mods en natives/ no cargan.',
    '{origem} substituiu {anterior} na biblioteca (versão nova do mesmo mod)':
        '{origem} reemplazó a {anterior} en la biblioteca (versión nueva del mismo mod)',
    '{pacote} (fora da biblioteca)':
        '{pacote} (fuera de la biblioteca)',
    '• Sem telemetria, sem conta, sem anúncio. Nada sobre você é enviado.\n• O Mod Manager só acessa a internet quando você baixa uma ferramenta de jogo (como o REFramework) ou verifica e baixa atualizações, e só nos endereços do GitHub.\n• Tudo o que ele fez fica na aba Atividade. Backups, biblioteca e logs ficam na pasta de dados.':
        '• Sin telemetría, sin cuenta, sin anuncios. No se envía nada sobre ti.\n• El Mod Manager solo se conecta a internet cuando descargas una herramienta de juego (como REFramework) o buscas y descargas actualizaciones, y solo a direcciones de GitHub.\n• Todo lo que hizo queda en la pestaña Actividad. Los respaldos, la biblioteca y los logs están en la carpeta de datos.',
    '• {arquivo}: {motivo}':
        '• {arquivo}: {motivo}',
    '• {mod}: a versão {antes} não está mais na biblioteca; fica a {agora}.':
        '• {mod}: la versión {antes} ya no está en la biblioteca; queda la {agora}.',
    '• {mod}: o pacote saiu da biblioteca; importe de novo para reinstalar.':
        '• {mod}: el paquete salió de la biblioteca; impórtalo de nuevo para reinstalar.',
    '• {nome} (substituiu {anterior})':
        '• {nome} (reemplazó {anterior})',
    '• {nome} {versao}: nenhum arquivo mudou.':
        '• {nome} {versao}: ningún archivo cambió.',
    '• {nome} {versao}: novos: {novos}, alterados: {alterados}, removidos: {removidos}.':
        '• {nome} {versao}: nuevos: {novos}, modificados: {alterados}, eliminados: {removidos}.',
    '• {nome}: addon novo ({n} arquivo).':
        '• {nome}: addon nuevo ({n} archivo).',
    '• {nome}: addon novo ({n} arquivos).':
        '• {nome}: addon nuevo ({n} archivos).',
    '• {nome}: não existe mais nesta versão.':
        '• {nome}: ya no existe en esta versión.',
    'Carrega os mods Lua (pastas mods/ e maps/). O basemod (mods/base) vem junto, conferido.':
        'Carga los mods Lua (carpetas mods/ y maps/). El basemod (mods/base) viene incluido, verificado.',
    'O zip do {framework} já traz {pasta}. Nada foi instalado.':
        'El zip de {framework} ya trae {pasta}. No se instaló nada.',
    'pode acessar a internet':
        'puede acceder a internet',
    'A lista de SHA-256 do {framework} que vem com o Mod Manager está estragada. Reinstale o Mod Manager.':
        'La lista de SHA-256 de {framework} que viene con Mod Manager está dañada. Reinstala Mod Manager.',
    'Falta baixar o {nome}.':
        'Falta descargar {nome}.',
    'Os arquivos do {pasta} baixados de github.com/{repo} não conferem com o SHA-256 esperado. Nada foi instalado.':
        'Los archivos de {pasta} descargados de github.com/{repo} no coinciden con el SHA-256 esperado. No se instaló nada.',
    'Abrir o site oficial':
        'Abrir el sitio oficial',
    'Só para o PAYDAY 2 atual (64-bit). Esta é a versão antiga (32-bit): o SuperBLT dela não sai pelo GitHub, então o Mod Manager não instala. Baixe pelo botão Abrir o site oficial (seção Legacy Branch) e siga o passo a passo de lá. Os mods de mod_overrides funcionam sem ele.':
        'Solo para el PAYDAY 2 actual (64 bits). Esta es la versión antigua (32 bits): su SuperBLT no se publica en GitHub, así que Mod Manager no lo instala. Descárgalo con el botón Abrir el sitio oficial (sección Legacy Branch) y sigue los pasos de allí. Los mods de mod_overrides funcionan sin él.',
    'Baixou e instalou {nome} {versao} de github.com/{repo} (commit {commit}, cada arquivo conferido pelo SHA-256)':
        'Descargó e instaló {nome} {versao} de github.com/{repo} (commit {commit}, cada archivo verificado por SHA-256)',
    'Biblioteca Lua que muitos mods e os mapas customizados (pasta maps/) precisam.':
        'Biblioteca Lua que muchos mods y los mapas personalizados (carpeta maps/) necesitan.',
    'Cada arquivo é conferido pelo SHA-256 da lista que vem com o Mod Manager.':
        'Cada archivo se verifica con la lista de SHA-256 que viene con Mod Manager.',
    'Commit fixo {commit}.':
        'Commit fijo {commit}.',
    'Esta é a versão do BeardLib para o PAYDAY 2 legacy (32-bit). Esta pasta tem a versão atual (64-bit).':
        'Esta es la versión de BeardLib para PAYDAY 2 legacy (32 bits). Esta carpeta tiene la versión actual (64 bits).',
    'O BeardLib 5.1 em diante só roda no PAYDAY 2 atual (64-bit). Esta pasta tem a versão antiga (32-bit).':
        'BeardLib 5.1 en adelante solo funciona en el PAYDAY 2 actual (64 bits). Esta carpeta tiene la versión antigua (32 bits).',
    'Baixar mods':
        'Descargar mods',
    'Abre no navegador o site onde a comunidade publica os mods deste jogo.':
        'Abre en el navegador el sitio donde la comunidad publica los mods de este juego.',
}
