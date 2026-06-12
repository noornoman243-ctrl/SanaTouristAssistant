<#
.SYNOPSIS
  Initialize (if needed), add remote, commit local changes and push to GitHub.

.PARAMETER RepoUrl
  Remote repository URL (HTTPS or SSH), e.g. https://github.com/USERNAME/REPO.git or git@github.com:USERNAME/REPO.git

.PARAMETER Branch
  Branch to push. Default: Sana-Tourism-Assistant

.PARAMETER CreateWithGH
  If set and GitHub CLI (`gh`) is available & authenticated, the script will try to create the remote repo using `gh`.

.EXAMPLE
  .\scripts\push_to_github.ps1 -RepoUrl 'https://github.com/USERNAME/desktop-tutorial.git' -Branch 'Sana-Tourism-Assistant'
#>

param(
    [Parameter(Mandatory=$true)]
    [string]$RepoUrl,

    [string]$Branch = "Sana-Tourism-Assistant",

    [switch]$CreateWithGH
)

Write-Host "--- push_to_github.ps1: starting ---"

# Check git
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "Git is not installed or not in PATH. Please install Git (https://git-scm.com/downloads) and try again."
    exit 1
}

# Go to repository root (assumes this script is in scripts/ inside repo)
try {
    $repoRoot = Resolve-Path (Join-Path $PSScriptRoot '..')
    Set-Location $repoRoot
} catch {
    Write-Warning "Could not change to repository root. Continuing in current directory."
}

# Ensure inside a git repo
$inside = (git rev-parse --is-inside-work-tree) 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "No git repository found here. Initializing..."
    git init
}

# Optionally create remote with gh
if ($CreateWithGH -and (Get-Command gh -ErrorAction SilentlyContinue)) {
    Write-Host "gh CLI found — attempting to create repo and push using gh..."
    gh repo create $RepoUrl --public --source=. --remote=origin --push
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Repository created and pushed via gh. Done."
        exit 0
    } else {
        Write-Warning "gh repo create failed or was cancelled. Falling back to manual remote add."
    }
}

# Add or update origin
$originUrl = $null
try { $originUrl = git remote get-url origin 2>$null } catch {}
if (-not $originUrl) {
    Write-Host "Adding remote 'origin' -> $RepoUrl"
    git remote add origin $RepoUrl
} elseif ($originUrl -ne $RepoUrl) {
    Write-Host "Remote 'origin' exists with URL: $originUrl"
    Write-Host "Updating origin URL to: $RepoUrl"
    git remote set-url origin $RepoUrl
} else {
    Write-Host "Remote 'origin' already set to $RepoUrl"
}

# Stage and commit if there are changes
$status = git status --porcelain
if ($status) {
    Write-Host "Staging changes..."
    git add -A
    Write-Host "Committing changes..."
    git commit -m "Auto commit: preparing to push" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "No commit made (maybe no changes to commit)."
    }
} else {
    Write-Host "No local changes to commit."
}

# Checkout/create the target branch
Write-Host "Switching/creating branch '$Branch'..."
git checkout -B $Branch
if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to create/switch to branch '$Branch'."
    exit 2
}

# Push
Write-Host "Pushing to origin/$Branch..."
git push -u origin $Branch
if ($LASTEXITCODE -ne 0) {
    Write-Error "Push failed. Common causes: authentication required, large files, or remote rejected the push."
    Write-Host "If using HTTPS and prompted for credentials, use a Personal Access Token (PAT)."
    Write-Host "If you prefer SSH, use a repo URL like git@github.com:USERNAME/REPO.git and ensure your SSH key is added to GitHub."
    exit 3
}

Write-Host "Push succeeded."
Write-Host "--- push_to_github.ps1: finished ---"
exit 0
