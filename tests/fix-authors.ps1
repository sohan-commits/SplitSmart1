$env:FILTER_BRANCH_SQUELCH_WARNING = "1"

git filter-branch -f --env-filter '
if [ "$GIT_AUTHOR_NAME" = "Your Name" ]; then
    export GIT_AUTHOR_NAME="sohan-commits"
    export GIT_AUTHOR_EMAIL="Sohanbsaboji@gmail.com"
fi
if [ "$GIT_COMMITTER_NAME" = "Your Name" ]; then
    export GIT_COMMITTER_NAME="sohan-commits"
    export GIT_COMMITTER_EMAIL="Sohanbsaboji@gmail.com"
fi
' -- main feature/sohan-foundation