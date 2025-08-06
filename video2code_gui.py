#!/usr/bin/env python3
"""
Video2Code Console GUI
A user-friendly menu interface for the video2code system
"""

import os
import sys
import subprocess
from pathlib import Path

def clear():
    """Clear the console screen"""
    os.system('cls' if os.name == 'nt' else 'clear')

def print_banner():
    """Print the application banner"""
    print("="*50)
    print("Video2Code - Console Menu")
    print("="*50)
    print("Encode any video into scannable posters!")
    print("="*50)

def main_menu():
    """Display the main menu and get user choice"""
    print_banner()
    print("1. Analyze video formats")
    print("2. Encode video as custom color grid")
    print("3. Decode video from poster")
    print("4. Create test video")
    print("5. Open output folder")
    print("6. Exit")
    print("="*50)
    return input("Choose an option (1-6): ").strip()

def get_video_path():
    """Get video file path from user"""
    print("\nAvailable video files:")
    
    # List MP4 files in current directory
    mp4_files = list(Path('.').glob('*.mp4'))
    if mp4_files:
        for i, file in enumerate(mp4_files, 1):
            size = file.stat().st_size
            print(f"   {i}. {file.name} ({size:,} bytes)")
        print(f"   {len(mp4_files) + 1}. Enter custom path")
        
        choice = input(f"\nSelect video file (1-{len(mp4_files) + 1}): ").strip()
        try:
            choice_num = int(choice)
            if 1 <= choice_num <= len(mp4_files):
                return str(mp4_files[choice_num - 1])
            elif choice_num == len(mp4_files) + 1:
                return input("Enter custom path: ").strip()
        except ValueError:
            pass
    
    return input("Enter the path to your video file: ").strip()

def run_command(cmd, cwd=None, show_cmd=True):
    """Run a command and handle errors"""
    if show_cmd:
        print(f"\n>>> {cmd}\n")
    
    try:
        result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(f"Warning: {result.stderr}")
        return result.returncode == 0
    except Exception as e:
        print(f"Error: {e}")
        return False

def analyze_formats():
    """Analyze video formats"""
    video = get_video_path()
    if not video:
        print("No video file specified!")
        return False
    
    if not Path(video).exists():
        print(f"File not found: {video}")
        return False
    
    print(f"\nAnalyzing formats for: {video}")
    return run_command(f'python video2code.py "{video}" --analyze')

def encode_video():
    """Encode video as custom color grid"""
    video = get_video_path()
    if not video:
        print("No video file specified!")
        return False
    
    if not Path(video).exists():
        print(f"File not found: {video}")
        return False
    
    print(f"\nEncoding video: {video}")
    success = run_command(f'python video2code.py "{video}" --format custom')
    
    if success:
        print("\nEncoding completed!")
        print("Check the 'barcode_output' folder for results")
    else:
        print("\nEncoding failed!")
    
    return success

def decode_video():
    """Decode video from poster"""
    if not Path("barcode_output").exists():
        print("No barcode_output folder found!")
        print("   Please encode a video first (option 2)")
        return False
    
    if not Path("barcode_output/decoder.py").exists():
        print("No decoder found in barcode_output folder!")
        print("   Please encode a video first (option 2)")
        return False
    
    print("\nDecoding video from poster...")
    success = run_command('python decoder.py', cwd="barcode_output")
    
    if success:
        print("\nDecoding completed!")
        print("Check 'barcode_output/reconstructed.mp4'")
    else:
        print("\nDecoding failed!")
    
    return success

def create_test_video():
    """Create a test video"""
    if Path("test_video.mp4").exists():
        print("Test video already exists!")
        overwrite = input("Overwrite? (y/N): ").strip().lower()
        if overwrite != 'y':
            return True
    
    print("\nCreating test video...")
    success = run_command('python create_test_video.py')
    
    if success:
        print("\nTest video created!")
        print("File: test_video.mp4")
    else:
        print("\nFailed to create test video!")
    
    return success

def open_output_folder():
    """Open the output folder"""
    if not Path("barcode_output").exists():
        print("No barcode_output folder found!")
        print("   Please encode a video first (option 2)")
        return False
    
    print("\nOpening output folder...")
    if os.name == 'nt':  # Windows
        os.system('explorer barcode_output')
    elif os.name == 'posix':  # macOS/Linux
        os.system('open barcode_output' if sys.platform == 'darwin' else 'xdg-open barcode_output')
    
    return True

def main():
    """Main application loop"""
    while True:
        try:
            choice = main_menu()
            
            if choice == "1":
                analyze_formats()
            elif choice == "2":
                encode_video()
            elif choice == "3":
                decode_video()
            elif choice == "4":
                create_test_video()
            elif choice == "5":
                open_output_folder()
            elif choice == "6":
                print("\nGoodbye!")
                break
            else:
                print("Invalid choice! Please enter 1-6")
            
            if choice in ["1", "2", "3", "4", "5"]:
                input("\nPress Enter to continue...")
                
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nUnexpected error: {e}")
            input("Press Enter to continue...")

if __name__ == "__main__":
    main() 