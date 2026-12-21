# Katalogda veri seti bul, kaynağını incele, kayıtlarını sorgula.
# Yeniden üretmek için depo kökünden: vhs docs/demo/discover.tape
Output docs/demo/discover.gif

Require izmir-data

Set Shell "bash"
Set FontSize 16
Set Width 1200
Set Height 640
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 40ms

Type "izmir-data search tuvalet --limit 3"
Enter
Sleep 4s

Type "clear" Enter
Type "izmir-data inspect akilli-tuvaletler"
Enter
Sleep 4s

Type "clear" Enter
Type "izmir-data datastore d87de3c1-9bc0-4a8c-842a-90cd2a30d03a --filter ILCE=KONAK --fields TESIS_ADI,MAHALLE"
Enter
Sleep 5s
