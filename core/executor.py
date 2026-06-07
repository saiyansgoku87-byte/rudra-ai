import os
import subprocess
import webbrowser
import pyautogui
import time
import logging
from collections.abc import Callable

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

APP_PATHS = {
    'notepad': 'notepad.exe',
    'calculator': 'calc.exe',
    'chrome': 'chrome.exe',
    'edge': 'msedge.exe',
    'explorer': 'explorer.exe',
    'paint': 'mspaint.exe',
    'wordpad': 'write.exe',
    'cmd': 'cmd.exe',
    'powershell': 'powershell.exe',
    'task manager': 'taskmgr.exe',
}

KNOWN_INSTALL_PATHS = {
    'chrome': [
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    ],
    'edge': [
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    ],
}


def execute_tasks(tasks: list[dict]) -> None:
    """
    Executes a list of tasks sequentially.
    
    Args:
        tasks: List of task dictionaries with 'action' and 'value' keys
    """
    if not tasks:
        logger.info("No tasks to execute")
        return
    
    logger.info(f"Starting execution of {len(tasks)} task(s)")
    
    for index, task in enumerate(tasks, 1):
        action = task.get('action')
        value = task.get('value')
        
        logger.info(f"[Task {index}] Executing action: {action}, value: {value}")
        
        try:
            if action == 'open_app':
                _open_app(value)
            elif action == 'search_google':
                _search_google(value)
            elif action == 'type':
                _type_text(value)
            elif action == 'copy':
                _copy()
            elif action == 'paste':
                _paste()
            else:
                logger.warning(f"Unknown action: {action}")
        except Exception as e:
            logger.error(f"Error executing action '{action}': {str(e)}")
        
        time.sleep(0.5)


def _open_app(app_name: str) -> None:
    """
    Opens a Windows application by name.
    
    Args:
        app_name: Name of the application to open
    """
    if not app_name:
        logger.warning("App name is empty")
        return

    normalized = app_name.lower().strip()
    candidates = _build_app_candidates(normalized)
    methods = _build_open_methods()
    attempts: list[str] = []

    for target in candidates:
        for method in methods:
            method_name = method.__name__
            try:
                method(target)
                logger.info(
                    "Successfully opened '%s' using %s with target '%s'",
                    normalized,
                    method_name,
                    target,
                )
                return
            except FileNotFoundError as exc:
                attempts.append(f"{method_name}({target}) -> FileNotFoundError: {exc}")
            except OSError as exc:
                attempts.append(f"{method_name}({target}) -> OSError: {exc}")
            except Exception as exc:
                attempts.append(f"{method_name}({target}) -> {type(exc).__name__}: {exc}")

    logger.error(
        "Unable to open application '%s'. Tried %d launch attempts. Details: %s",
        normalized,
        len(attempts),
        " | ".join(attempts) if attempts else "No attempts were executed",
    )


def _build_app_candidates(app_name: str) -> list[str]:
    candidates: list[str] = []
    mapped = APP_PATHS.get(app_name)

    if mapped:
        candidates.append(mapped)
    candidates.append(app_name)

    if not app_name.endswith('.exe'):
        candidates.append(f"{app_name}.exe")

    for full_path in KNOWN_INSTALL_PATHS.get(app_name, []):
        if os.path.exists(full_path):
            candidates.append(full_path)

    # Preserve order while removing duplicates.
    seen = set()
    deduped: list[str] = []
    for item in candidates:
        if item and item not in seen:
            seen.add(item)
            deduped.append(item)
    return deduped


def _build_open_methods() -> list[Callable[[str], None]]:
    methods: list[Callable[[str], None]] = [_open_with_subprocess, _open_with_startfile]
    return methods


def _open_with_subprocess(target: str) -> None:
    subprocess.Popen(target)


def _open_with_startfile(target: str) -> None:
    os.startfile(target)


def _search_google(query: str) -> None:
    """
    Opens browser and searches Google for the query.
    
    Args:
        query: Search query string
    """
    if not query:
        logger.warning("Search query is empty")
        return
    
    try:
        search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        webbrowser.open(search_url)
        logger.info(f"Opened Google search for: {query}")
    except Exception as e:
        logger.error(f"Failed to open search: {str(e)}")


def _type_text(text: str) -> None:
    """
    Types text using keyboard automation.
    
    Args:
        text: Text to type
    """
    if not text:
        logger.warning("Text to type is empty")
        return
    
    try:
        time.sleep(0.3)
        pyautogui.typewrite(text, interval=0.05)
        logger.info(f"Successfully typed: {text}")
    except pyautogui.FailSafeException:
        logger.error("Fail-safe triggered during typing (mouse moved to corner)")
    except Exception as e:
        logger.error(f"Failed to type text: {str(e)}")


def _copy() -> None:
    """
    Copies selected text to clipboard.
    """
    try:
        pyautogui.hotkey('ctrl', 'c')
        logger.info("Copy command executed")
    except Exception as e:
        logger.error(f"Failed to copy: {str(e)}")


def _paste() -> None:
    """
    Pastes text from clipboard.
    """
    try:
        pyautogui.hotkey('ctrl', 'v')
        logger.info("Paste command executed")
    except Exception as e:
        logger.error(f"Failed to paste: {str(e)}")
