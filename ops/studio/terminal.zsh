# Studio interactive terminal; sourced once after the managed environment.
[[ -o interactive ]] || return
[[ -n ${WORK_AGENT_TERMINAL_LOADED:-} ]] && return
typeset -g WORK_AGENT_TERMINAL_LOADED=1

HISTFILE="$HOME/.zsh_history"
HISTSIZE=20000
SAVEHIST=20000
setopt HIST_IGNORE_SPACE HIST_IGNORE_ALL_DUPS HIST_SAVE_NO_DUPS
setopt INC_APPEND_HISTORY INTERACTIVE_COMMENTS AUTO_CD
bindkey -e
bindkey '^[[1;3D' backward-word
bindkey '^[[1;3C' forward-word
bindkey '^[[H' beginning-of-line
bindkey '^[[F' end-of-line

autoload -Uz compinit
typeset -U fpath
fpath=(/opt/homebrew/share/zsh/site-functions $fpath)
compinit -d "$HOME/.cache/zsh/zcompdump"
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'
export EDITOR=vim
export VISUAL=code
export LESS='-R'
export FZF_DEFAULT_COMMAND='fd --type f --hidden --exclude .git'
export FZF_CTRL_T_COMMAND="$FZF_DEFAULT_COMMAND"
export FZF_ALT_C_COMMAND='fd --type d --hidden --exclude .git'
export FZF_DEFAULT_OPTS='--height=45% --layout=reverse --border'

alias ll='eza -lah --group-directories-first'
alias lt='eza --tree --level=2 --group-directories-first'
alias c='clear'
alias ..='cd ..'
alias gs='git status --short --branch'
alias gd='git diff'
alias gds='git diff --staged'
alias gl='git log --oneline --decorate -20'
alias ports='lsof -nP -iTCP -sTCP:LISTEN'
alias work='cd "$HOME/Project/work-agent"'
alias studio-health='"$HOME/.local/share/work-agent/venv/bin/python" -m json.tool "$HOME/Library/Application Support/WorkAgent/health-latest.json"'
alias proxy-check='curl --fail --max-time 20 --proxy http://127.0.0.1:7890 --output /dev/null --write-out "%{http_code}\n" https://www.apple.com'

[[ -o zle ]] && (( $+commands[fzf] )) && source <(fzf --zsh)
(( $+commands[zoxide] )) && eval "$(zoxide init zsh)"
[[ -o zle && ${TERM:-dumb} != dumb ]] && (( $+commands[starship] )) && eval "$(starship init zsh)"
[[ -r /opt/homebrew/share/zsh-autosuggestions/zsh-autosuggestions.zsh ]] && source /opt/homebrew/share/zsh-autosuggestions/zsh-autosuggestions.zsh
if [[ ${TERM_PROGRAM:-} == iTerm.app ]]; then
  for integration in "/Applications/iTerm.app/Contents/Resources/iterm2_shell_integration.zsh" "$HOME/Applications/iTerm.app/Contents/Resources/iterm2_shell_integration.zsh"; do
    if [[ -r "$integration" ]]; then
      source "$integration"
      break
    fi
  done
fi
# Syntax highlighting must be sourced last.
[[ -r /opt/homebrew/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh ]] && source /opt/homebrew/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
