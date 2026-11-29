#!/usr/bin/bash
cat > rc << EOF
sachygitroot="$(pwd)"
sachyvnvdir="\$sachygitroot/venv"
sachygenpy="\$sachygitroot/frontend_src/generate.py"

a() {
    source "\$sachyvnvdir/bin/activate"
}

alias _twcss="npx @tailwindcss/cli"
alias itwcss="npm install tailwindcss @tailwindcss/cli"

twcss() {
    _twcss -i "\$1" -o "\$2"
}
genpy() {
    _pwd="\$(pwd)"
    cd "\$sachyfrontsrc"
    "\$sachygenpy" "\$sachygitroot"
    cd "\$_pwd"
    unset _pwd
}
EOF

source rc
