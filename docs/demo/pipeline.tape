# NDJSON çıktısını jq ve standart Unix araçlarına aktar.
# Yeniden üretmek için depo kökünden: vhs docs/demo/pipeline.tape
Output docs/demo/pipeline.gif

Require izmir-data
Require jq

Set Shell "bash"
Set FontSize 16
Set Width 1200
Set Height 520
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 40ms

Type "izmir-data get nobetcieczaneler --format ndjson | jq -r .Bolge | sort | uniq -c | sort -rn | head -5"
Enter
Sleep 5s

Type "clear" Enter
Type "izmir-data get cbs/plajlar --format ndjson | jq -r .ILCE | sort | uniq -c | sort -rn | head -5"
Enter
Sleep 5s
