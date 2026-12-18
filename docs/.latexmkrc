# Usa LuaLaTeX (pdf_mode = 4) come motore predefinito
$pdf_mode = 4;

# Opzioni predefinite per LuaLaTeX (SyncTeX attivo ed errori leggibili)
$lualatex = 'lualatex -file-line-error -synctex=1 -interaction=nonstopmode %O %S';

# Sposta sia i file ausiliari sia il PDF finale nella sottocartella "build"
$out_dir = 'build';
$aux_dir = 'build';
$emulate_aux = 1;

# Pulizia estesa con `latexmk -c` o `:VimtexClean`
$clean_ext = 'synctex.gz synctex.gz(busy) run.xml tex.bak bbl bcf fdb_latexmk run tdo %R-blx.bib';
