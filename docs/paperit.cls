%% paperit.cls
%% Classe per articoli di fisica in italiano.
%% Basata su revtex4-2 con babel italiano, siunitx, physics e
%% caption italiane (Figura / Tabella).
%%
%% Uso:
%%   \documentclass{paperit}
%%
%% Fornisce:
%%   - Layout revtex4-2 (aps, two column, reprint)
%%   - Babel italiano
%%   - siunitx (\qty, \SI, \unit) con locale it_IT
%%   - physics (\dv, \pdv, \vb, \ket, \bra, …)
%%     NB: \qty di physics viene DISABILITATO ad AtBeginDocument
%%         in modo che vinca la versione siunitx.
%%   - Sezioni numerate (1 / 1.1) e non numerate con \section*
%%   - Caption: "Figura N:" e "Tabella N:" in italiano
%%   - cleveref con nomi italiani
%%   - booktabs, graphicx, amsmath, amssymb già caricati

\NeedsTeXFormat{LaTeX2e}[2020/02/02]
\ProvidesClass{paperit}[2026/05/31 v1.0 Classe articolo fisica italiano]

%% ---------------------------------------------------------------
%% Opzioni passate a revtex4-2
%% ---------------------------------------------------------------
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{revtex4-2}}
%% Colonne scelte dal documento: [onecolumn] o [twocolumn] (default: twocolumn)
\newif\ifpaperit@onecol
\DeclareOption{onecolumn}{\paperit@onecoltrue}
\DeclareOption{twocolumn}{\paperit@onecolfalse}
\ProcessOptions\relax

%% \label originale del kernel (revtex lo ridefinisce)
\let\paperit@kernellabel\label

\ifpaperit@onecol
	\LoadClass[%
		aps,%
		onecolumn,%
		amsmath,%
		amssymb,%
		floatfix%
	]{revtex4-2}
\else
	\LoadClass[%
		aps,%
		twocolumn,%
		reprint,%
		amsmath,%
		amssymb,%
		floatfix%
	]{revtex4-2}
\fi

%% \date: revtex4-2 la stampa centrata dopo gli autori; senza "Dated:"
\renewcommand{\date}[1]{\frontmatter@date[]{#1}}

%% ---------------------------------------------------------------
%% Font e codifica
%% ---------------------------------------------------------------
\RequirePackage{iftex}
\iftutex
	% LuaTeX / XeTeX: UTF-8 è già nativo, non serve inputenc
\else
	\RequirePackage[T1]{fontenc}
	\RequirePackage[utf8]{inputenc}
\fi

%% ---------------------------------------------------------------
%% Lingua
%% ---------------------------------------------------------------
\RequirePackage[italian]{babel}

%% ---------------------------------------------------------------
%% Colori (necessario per hyperref con colorlinks)
%% ---------------------------------------------------------------
\RequirePackage[dvipsnames,svgnames,x11names]{xcolor}

%% ---------------------------------------------------------------
%% Matematica
%% ---------------------------------------------------------------
\RequirePackage{amsmath}
\RequirePackage{amssymb}

%% ---------------------------------------------------------------
%% siunitx  — caricato PRIMA di physics per gestire il conflitto
%% ---------------------------------------------------------------
\RequirePackage{siunitx}
\sisetup{
	locale               = IT,
	output-decimal-marker = {.},
	uncertainty-mode     = separate,
	range-phrase         = { -- },
	list-final-separator = { e },
}

%% ---------------------------------------------------------------
%% physics — opzionale: non tutte le installazioni TeX includono physics.sty
%% ---------------------------------------------------------------
%% Zittisce il warning di siunitx: \qty viene gia ripristinato sotto
\ExplSyntaxOn
\msg_redirect_name:nnn { siunitx } { physics-pkg } { none }
\ExplSyntaxOff
\IfFileExists{physics.sty}{%
	\RequirePackage{physics}%
	%% AtBeginDocument: ripristina \qty di siunitx
	\AtBeginDocument{\RenewCommandCopy\qty\SI}%
}{%
	\ClassWarningNoLine{paperit}{physics.sty non trovato; uso notazione matematica di base}%
	\NewDocumentCommand{\dv}{o m g}{%
		\IfNoValueTF{#3}%
		{\frac{\mathrm{d}}{\mathrm{d}#2}}%
		{\IfNoValueTF{#1}{\frac{\mathrm{d}#2}{\mathrm{d}#3}}{\frac{\mathrm{d}^{#1}#2}{\mathrm{d}#3^{#1}}}}%
	}
	\NewDocumentCommand{\pdv}{o m g}{%
		\IfNoValueTF{#3}%
		{\frac{\partial}{\partial #2}}%
		{\IfNoValueTF{#1}{\frac{\partial #2}{\partial #3}}{\frac{\partial^{#1}#2}{\partial #3^{#1}}}}%
	}
	\NewDocumentCommand{\vb}{m}{\boldsymbol{#1}}
	\NewDocumentCommand{\ket}{m}{\lvert #1\rangle}
	\NewDocumentCommand{\bra}{m}{\langle #1\rvert}
	\NewDocumentCommand{\braket}{m m}{\langle #1\mid #2\rangle}
}

%% ---------------------------------------------------------------
%% Grafica e tabelle
%% ---------------------------------------------------------------
\RequirePackage{graphicx}
\RequirePackage{booktabs}
\RequirePackage{array}
\RequirePackage{multirow}
\RequirePackage{placeins}
\RequirePackage{adjustbox}
\RequirePackage{tikz}
\usetikzlibrary{arrows.meta,calc,positioning,decorations.pathmorphing,patterns}

%% ---------------------------------------------------------------
%% Hyperref e cleveref (cleveref VA dopo hyperref)
%% ---------------------------------------------------------------
%% Ripristina \label prima di hyperref: evita il warning di nameref
\let\label\paperit@kernellabel
\RequirePackage{hyperref}
\hypersetup{
	colorlinks = true,
	linkcolor  = {blue!70!black},
	citecolor  = {green!50!black},
	urlcolor   = {blue!70!black},
}

\RequirePackage[italian]{cleveref}
\crefname{figure}{figura}{figure}
\Crefname{figure}{Figura}{Figure}
\crefname{table}{tabella}{tabelle}
\Crefname{table}{Tabella}{Tabelle}
\crefname{section}{sez.}{sezioni}
\Crefname{section}{Sez.}{Sezioni}
\crefname{appendix}{appendice}{appendici}
\Crefname{appendix}{Appendice}{Appendici}

%% ---------------------------------------------------------------
%% Caption in italiano
%% ---------------------------------------------------------------
\AtBeginDocument{%
	\renewcommand{\figurename}{Figura}%
	\renewcommand{\tablename}{Tabella}%
	\renewcommand{\thesection}      {\arabic{section}}%
	\renewcommand{\thesubsection}   {\arabic{section}.\arabic{subsection}}%
	\renewcommand{\thesubsubsection}{\arabic{section}.\arabic{subsection}.\arabic{subsubsection}}%
	\renewcommand{\thetable}        {\arabic{table}}%
	\renewcommand{\thefigure}       {\arabic{figure}}%
	\renewcommand{\theequation}     {\arabic{equation}}%
}

%% Didascalie: "Figura 1: ..." in corsivo (senza il pacchetto caption)
\AtBeginDocument{%
	\long\def\@makecaption#1#2{%
		\par\vskip\abovecaptionskip
		{\itshape\centering #1: #2\par}%
		\vskip\belowcaptionskip
	}%
}

\endinput
