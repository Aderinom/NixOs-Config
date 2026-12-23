{vars, ...}: {
  programs.git.enable = true;
  programs.git.lfs.enable = true;

  programs.delta.enable = true;
  programs.delta.enableGitIntegration = true;

  programs.git.ignores = [
    # No trailing slash, so the pattern also matches a symlink to a shared _local folder.
    "_local"
    # The comment threads of the CodeReview.json extension, see the util-code-threads skill.
    ".review/"
    "**/.claude/settings.local.json"
  ];

  programs.git.settings = {
    user.email = vars.gitMail;
    user.name = vars.gitName;

    commit.gpgsign = true;
    user.signingkey = "~/.ssh/sign-key.pub";
    gpg.format = "ssh";

    url."ssh://git@github.com/".insteadOf = "https://github.com/";

    core.editor = "code";
    core.ignorecase = false;

    merge.conflictStyle = "zdiff3";

    init.defaultBranch = "main";

    push.autoSetupRemote = true;
    pull.rebase = true;

    fetch.prune = true;

    gc.autoDetach = true;
    gc.writeCommitGraph = true;

    rebase.autosquash = true;
    rebase.autostash = true;
    rebase.updateRefs = true;

    # Try to rememboer how to resolve certain conflicts
    rerere.enabled = true;

    # Eagerly check objects for integrity
    transfer.fsckObjects = true;
    fetch.fsckObjects = true;
    receive.fsckObjects = true;
  };
}
