# GIF del README. Regenerar desde la raíz del repo con: vhs demo/demo.tape
# Audio: "Funk Game Loop" de Kevin MacLeod (incompetech.com), CC BY 4.0.

Output demo/demo.gif

Require cratedig

Set Shell bash
Set Theme "Catppuccin Mocha"
Set FontSize 20
Set Width 1200
Set Height 400
Set Padding 28
Set TypingSpeed 45ms
Set WindowBar Colorful

Hide
Type "cd $(mktemp -d) && export PS1='\[\e[1;35m\]❯\[\e[0m\] ' && clear"
Enter
Show

Sleep 600ms
Type "cratedig https://youtu.be/1RYZHGUmwZI samples --start 0:04 --end 0:20 --camelot"
Sleep 700ms
Enter

Wait+Screen@30s /Nombre del archivo/
Sleep 900ms
Type "funkloop"
Sleep 400ms
Enter

Wait+Screen@60s /Guardado como/
Sleep 1.2s
Type "ls samples"
Sleep 300ms
Enter
Sleep 3.5s
