from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# The ONLY folder file operations may touch. Tests replace this value.
WORKSPACE: Path = Path.home() / "VoiceLinuxWorkspace"

MAX_NAME_LENGTH = 100
MAX_SPOKEN_ITEMS = 10  # do not read out hundreds of names


@dataclass
class OperationResult:
    """Result of one operation (shared shape from Section 9.2)."""

    success: bool
    message: str
    items: list = field(default_factory=list)


MESSAGES = {
    "en": {
        "name_empty": "The name is empty. Please say a name.",
        "name_slash": "The name cannot contain slashes.",
        "name_dots": "That name is not allowed.",
        "name_hidden": "Names cannot start with a dot.",
        "name_long": "The name is too long.",
        "outside": "That location is outside the safe folder or is a symbolic link.",
        "ambiguous": "More than one item matches {name}. Please specify the exact name.",
        "file_created": "File {name} was created.",
        "folder_created": "Folder {name} was created.",
        "exists": "{name} already exists.",
        "list_empty": "Your workspace is empty.",
        "list_result": "You have {count} items: {names}.",
        "not_found": "I could not find {name}.",
        "renamed": "{old} was renamed to {new}.",
        "deleted": "{name} was deleted.",
        "folder_not_empty": "Folder {name} is not empty, so I did not delete it.",
        "failed": "The operation failed.",
    },
    "ar": {
        "name_empty": "الاسم فارغ. من فضلك قل اسما.",
        "name_slash": "لا يمكن أن يحتوي الاسم على شرطة مائلة.",
        "name_dots": "هذا الاسم غير مسموح.",
        "name_hidden": "لا يمكن أن يبدأ الاسم بنقطة.",
        "name_long": "الاسم طويل جدا.",
        "outside": "هذا المكان خارج المجلد الآمن أو رابط رمزي.",
        "ambiguous": "يوجد أكثر من عنصر يطابق {name}. حدد الاسم بالضبط.",
        "file_created": "تم إنشاء الملف {name}.",
        "folder_created": "تم إنشاء المجلد {name}.",
        "exists": "{name} موجود بالفعل.",
        "list_empty": "مساحة العمل فارغة.",
        "list_result": "لديك {count} عناصر: {names}.",
        "not_found": "لم أجد {name}.",
        "renamed": "تمت إعادة تسمية {old} إلى {new}.",
        "deleted": "تم حذف {name}.",
        "folder_not_empty": "المجلد {name} ليس فارغا، لذلك لم أحذفه.",
        "failed": "فشلت العملية.",
    },
}


def _msg(language: str, key: str, **values) -> str:
    table = MESSAGES.get(language, MESSAGES["en"])
    return table[key].format(**values)


def _fail(language: str, key: str, **values) -> OperationResult:
    return OperationResult(False, _msg(language, key, **values), [])


# --------------------------------------------------------------------------
# Workspace
# --------------------------------------------------------------------------
def ensure_workspace() -> Path:
    """Create the workspace with owner-only permissions (mode 700)."""
    if WORKSPACE.is_symlink():
        raise OSError("The workspace must not be a symbolic link")
    WORKSPACE.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        WORKSPACE.chmod(0o700)  # also fixes a folder created earlier
    except OSError:
        pass  # e.g. filesystems without Unix permissions
    return WORKSPACE


# --------------------------------------------------------------------------
# Validation helpers
# --------------------------------------------------------------------------
def validate_name(name) -> str | None:
    """Return None if the name is safe, otherwise a message key explaining why."""
    if not isinstance(name, str) or not name.strip():
        return "name_empty"
    name = name.strip()
    if "/" in name or "\\" in name or "\x00" in name:
        return "name_slash"
    if name in (".", ".."):
        return "name_dots"
    if name.startswith("."):
        return "name_hidden"  # hidden files would be invisible to list_files
    if len(name) > MAX_NAME_LENGTH:
        return "name_long"
    return None


def resolve_in_workspace(name: str) -> Path | None:
    """Join name to the workspace, resolve it, and make sure it stays inside.

    Reject symbolic links even when they point inside the workspace so a
    command never renames or removes a different item from the one named.
    """
    if validate_name(name) or WORKSPACE.is_symlink():
        return None
    root = WORKSPACE.resolve()
    target = root / name.strip()
    if target.is_symlink() or target == root or not target.is_relative_to(root):
        return None
    return target


def _checked_path(name, language: str):
    """Validate a name and resolve it. Returns (path, None) or (None, error)."""
    problem = validate_name(name)
    if problem:
        return None, _fail(language, problem)
    path = resolve_in_workspace(name)
    if path is None:
        return None, _fail(language, "outside")
    return path, None


# --------------------------------------------------------------------------
# Operations
# --------------------------------------------------------------------------
def list_files(language: str = "en") -> OperationResult:
    """List the workspace: folders first, hidden items skipped."""
    try:
        ensure_workspace()
        entries = [p for p in WORKSPACE.iterdir() if not p.name.startswith(".") and not p.is_symlink()]
        folders = sorted(p.name for p in entries if p.is_dir())
        files = sorted(p.name for p in entries if not p.is_dir())
    except OSError:
        return _fail(language, "failed")

    names = folders + files
    if not names:
        return OperationResult(True, _msg(language, "list_empty"), [])

    spoken = ", ".join(names[:MAX_SPOKEN_ITEMS])
    message = _msg(language, "list_result", count=len(names), names=spoken)
    return OperationResult(True, message, names)


def create_file(name, language: str = "en") -> OperationResult:
    """Create an empty file. Adds .txt if there is no extension. Never overwrites."""
    problem = validate_name(name)
    if problem:
        return _fail(language, problem)
    name = name.strip()
    if not Path(name).suffix:
        name += ".txt"

    try:
        ensure_workspace()
        path, error = _checked_path(name, language)
        if error:
            return error
        with open(path, "x"):  # mode "x" = fail if the file already exists
            pass
    except FileExistsError:
        return _fail(language, "exists", name=name)
    except OSError:
        return _fail(language, "failed")
    return OperationResult(True, _msg(language, "file_created", name=name), [name])


def create_folder(name, language: str = "en") -> OperationResult:
    """Create a folder. Fails if it already exists."""
    try:
        ensure_workspace()
        path, error = _checked_path(name, language)
        if error:
            return error
        path.mkdir()  # exist_ok=False -> FileExistsError if present
    except FileExistsError:
        return _fail(language, "exists", name=name.strip())
    except OSError:
        return _fail(language, "failed")
    return OperationResult(
        True, _msg(language, "folder_created", name=name.strip()), [name.strip()]
    )


# --------------------------------------------------------------------------
# Week 3: rename and delete
# --------------------------------------------------------------------------
def _find_existing(name, language: str):
    """Find an existing item inside the workspace.

    "notes" also matches "notes.txt", because create_file adds .txt.
    Falls back to case-insensitive matching for voice commands.
    Returns (path, None) or (None, error result).
    """
    problem = validate_name(name)
    if problem:
        return None, _fail(language, problem)
    name = name.strip()
    candidates = [name]
    if not Path(name).suffix:
        candidates.append(name + ".txt")
    for candidate in candidates:
        path = resolve_in_workspace(candidate)
        if path is None:
            return None, _fail(language, "outside")
        if path.exists():
            return path, None

    # Case-insensitive fallback when Whisper capitalizes spoken filenames
    if WORKSPACE.exists():
        wanted = {c.lower() for c in candidates}
        matches = [entry for entry in WORKSPACE.iterdir()
                   if entry.name.lower() in wanted]
        if len(matches) > 1:
            return None, _fail(language, "ambiguous", name=name)
        if matches:
            path = resolve_in_workspace(matches[0].name)
            if path is None:
                return None, _fail(language, "outside")
            if path.exists():
                return path, None

    return None, _fail(language, "not_found", name=name)


def rename_file(old_name, new_name, language: str = "en") -> OperationResult:
    """Rename a file or folder inside the workspace. Never overwrites."""
    try:
        ensure_workspace()
        source, error = _find_existing(old_name, language)
        if error:
            return error

        problem = validate_name(new_name)
        if problem:
            return _fail(language, problem)
        new_name = new_name.strip()
        # "rename notes to report" keeps the file's extension (.txt)
        if source.is_file() and not Path(new_name).suffix:
            new_name += source.suffix

        target, error = _checked_path(new_name, language)
        if error:
            return error
        # Path.rename silently overwrites on Linux, so check first.
        if target.exists() or target.is_symlink():
            return _fail(language, "exists", name=new_name)

        old_display = source.name
        source.rename(target)
    except OSError:
        return _fail(language, "failed")
    message = _msg(language, "renamed", old=old_display, new=new_name)
    return OperationResult(True, message, [new_name])


def delete_file(name, language: str = "en") -> OperationResult:
    """Delete a file, or an EMPTY folder. Never deletes a folder's contents.

    This function only deletes. Asking the user to confirm is the job of the
    validation layer and the GUI (DELETE_FILE needs confirmation).
    """
    try:
        ensure_workspace()
        path, error = _find_existing(name, language)
        if error:
            return error
        deleted_name = path.name
        if path.is_dir():
            if any(path.iterdir()):
                return _fail(language, "folder_not_empty", name=deleted_name)
            path.rmdir()
        else:
            path.unlink()
    except OSError:
        return _fail(language, "failed")
    return OperationResult(
        True, _msg(language, "deleted", name=deleted_name), [deleted_name]
    )
