import os
import sys
from core.brain import interpret_command
from core.executor import execute_tasks

def clear_screen() -> None:
    """Clears terminal screen."""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header() -> None:
    """Prints welcome header."""
    print("\n" + "="*60)
    print("  RUDRA - AI Assistant")
    print("="*60)
    print("Commands: 'start rudra' | 'stop rudra' | 'exit'")
    print("="*60 + "\n")


def run() -> None:
    """
    Main execution loop for Rudra AI assistant.
    """
    clear_screen()
    print_header()
    
    is_active = False
    
    while True:
        try:
            if is_active:
                prompt = ">>> "
            else:
                prompt = "[OFF] >>> "
            
            user_input = input(prompt).strip()
            
            if not user_input:
                continue
            
            # Check system commands first
            if user_input.lower() == "exit":
                print("\n[INFO] Shutting down Rudra...")
                break
            
            if user_input.lower() == "start rudra":
                is_active = True
                print("[INFO] Rudra activated")
                continue
            
            if user_input.lower() == "stop rudra":
                is_active = False
                print("[INFO] Rudra deactivated")
                continue
            
            # Process commands only if Rudra is active
            if not is_active:
                print("[WARNING] Rudra is not active. Say 'start rudra' to activate.")
                continue
            
            print(f"[USER] {user_input}")
            
            # Parse command
            tasks = interpret_command(user_input)
            
            if not tasks:
                print("[INFO] No valid tasks detected")
                continue
            
            print(f"[TASKS] Detected {len(tasks)} task(s):")
            for idx, task in enumerate(tasks, 1):
                print(f"  {idx}. {task['action']} → {task['value']}")
            
            # Execute tasks
            print("[EXEC] Starting task execution...\n")
            execute_tasks(tasks)
            print("\n[INFO] Tasks completed\n")
        
        except KeyboardInterrupt:
            print("\n\n[INFO] Interrupted by user. Type 'exit' to quit.")
        except Exception as e:
            print(f"[ERROR] {str(e)}")


if __name__ == "__main__":
    try:
        run()
    except Exception as e:
        print(f"[FATAL] {str(e)}")
        sys.exit(1)
