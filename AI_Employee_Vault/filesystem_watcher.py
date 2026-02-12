import os
import time
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from dateutil import parser
import shutil
import sys
import traceback
from threading import Lock
import threading


class InboxHandler(FileSystemEventHandler):
    """
    Handles file system events in the Inbox directory.
    When a new file is detected, creates a markdown file in Needs_Action/
    with YAML frontmatter and moves the original file to Processing/
    """
    
    def __init__(self, inbox_dir, needs_action_dir, processing_dir, logs_dir):
        super().__init__()
        self.inbox_dir = Path(inbox_dir)
        self.needs_action_dir = Path(needs_action_dir)
        self.processing_dir = Path(processing_dir)
        self.logs_dir = Path(logs_dir)
        self.lock = Lock()  # Thread safety for file operations
        
        # Track files that are being processed to avoid duplicates
        self.processing_tracker = set()
        
        # Create directories if they don't exist
        self.needs_action_dir.mkdir(parents=True, exist_ok=True)
        self.processing_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup logger for this handler
        self.logger = logging.getLogger('InboxHandler')
    
    def on_created(self, event):
        """Handle file creation events in the monitored directory."""
        if event.is_directory:
            return
        
        # Use lock to prevent race conditions
        with self.lock:
            self._schedule_file_processing(event.src_path)
    
    def on_moved(self, event):
        """Handle file move events in the monitored directory."""
        if event.is_directory:
            return
        
        # Use lock to prevent race conditions
        with self.lock:
            self._schedule_file_processing(event.dest_path)
    
    def _schedule_file_processing(self, file_path):
        """Schedule file processing with a delay to ensure file is completely written."""
        file_path = Path(file_path)
        
        # Check if file exists and is accessible
        if not file_path.exists():
            return
            
        # Check if this file is already being processed
        file_key = str(file_path)
        if file_key in self.processing_tracker:
            return
            
        # Add to tracker to prevent duplicate processing
        self.processing_tracker.add(file_key)
        
        # Schedule delayed processing to ensure file is fully written
        def delayed_process():
            time.sleep(1)  # Wait a bit to ensure file is fully written
            try:
                self._process_new_file(str(file_path))
            finally:
                # Remove from tracker after processing
                with self.lock:
                    self.processing_tracker.discard(file_key)
        
        # Run in a separate thread to not block the file system watcher
        thread = threading.Thread(target=delayed_process)
        thread.daemon = True
        thread.start()

    def _process_new_file(self, file_path):
        """Process a newly detected file."""
        try:
            file_path = Path(file_path)
            
            # Verify the file still exists
            if not file_path.exists():
                self.logger.warning(f"File no longer exists: {file_path}")
                return
            
            # Sometimes the file is still being written to when the event fires
            # So we'll wait a bit and check if the file is accessible
            max_retries = 5
            retry_count = 0
            
            while retry_count < max_retries:
                try:
                    # Check if file exists and is accessible
                    if file_path.exists():
                        # Try to get file stats to see if it's locked by another process
                        file_stat = file_path.stat()
                        break
                except (OSError, IOError) as e:
                    self.logger.warning(f"File {file_path} is not accessible yet (attempt {retry_count + 1}): {e}")
                    time.sleep(0.5)
                    retry_count += 1
            
            if retry_count >= max_retries:
                self.logger.error(f"Could not access file {file_path} after {max_retries} attempts. Skipping.")
                return
            
            # Calculate file metadata
            file_size = file_path.stat().st_size
            file_name = file_path.name
            file_ext = file_path.suffix.lower()
            creation_time = datetime.fromtimestamp(file_path.stat().st_ctime)
            
            # Generate unique ID based on timestamp
            unique_id = f"FILE_{int(time.time() * 1000000)}"
            
            # Create markdown file in Needs_Action/ with YAML frontmatter
            markdown_filename = f"{unique_id}_{file_name.replace('.', '_')}.md"
            markdown_path = self.needs_action_dir / markdown_filename
            
            # Create YAML frontmatter
            yaml_frontmatter = f"""---
type: action_item
source: file_drop
created: "{creation_time.isoformat()}Z"
file_name: "{file_name}"
file_size: {file_size}
file_type: "{file_ext}"
status: pending
priority: normal
id: "{unique_id}"
---
"""
            
            # Create markdown content
            current_time = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
            markdown_content = f"""{yaml_frontmatter}

# {file_name}

## File Details
- **Original Name:** {file_name}
- **Size:** {file_size} bytes
- **Type:** {file_ext}
- **Detected:** {current_time}
- **Source Path:** {file_path.absolute()}

## Suggested Actions
- [ ] Review file content
- [ ] Determine appropriate processing steps
- [ ] Assign priority level
- [ ] Plan next actions

## Notes
- Automatically generated by Atlas FileSystem Watcher
- Original file moved to Processing/ directory
- Awaiting human review and approval

---
*Generated by Atlas FileSystem Watcher on {current_time}*
"""
            
            # Write the markdown file
            with open(markdown_path, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            
            self.logger.info(f"Created action item: {markdown_path.name}")
            
            # Move the original file to Processing/ directory
            processed_file_path = self.processing_dir / file_name
            
            # Handle potential naming conflicts
            counter = 1
            original_processed_path = processed_file_path
            while processed_file_path.exists():
                stem = original_processed_path.stem
                suffix = original_processed_path.suffix
                processed_file_path = self.processing_dir / f"{stem}_{counter}{suffix}"
                counter += 1
            
            # Move the file with retry logic for locked files
            max_move_retries = 3
            move_retry_count = 0
            
            while move_retry_count < max_move_retries:
                try:
                    shutil.move(str(file_path), str(processed_file_path))
                    self.logger.info(f"Moved original file to: {processed_file_path}")
                    break
                except (PermissionError, OSError) as e:
                    self.logger.warning(f"Could not move file {file_path} (attempt {move_retry_count + 1}): {e}")
                    time.sleep(1)
                    move_retry_count += 1
            
            if move_retry_count >= max_move_retries:
                self.logger.error(f"Failed to move file {file_path} after {max_move_retries} attempts")
                
        except Exception as e:
            self.logger.error(f"Error processing file {file_path}: {str(e)}")
            self.logger.debug(traceback.format_exc())


def setup_logging(logs_dir):
    """Setup logging configuration."""
    # Create logs directory if it doesn't exist
    logs_dir = Path(logs_dir)
    logs_dir.mkdir(parents=True, exist_ok=True)
    
    # Create a logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create file handler for daily log files
    log_filename = f"watcher_{datetime.now().strftime('%Y-%m-%d')}.log"
    file_handler = logging.FileHandler(logs_dir / log_filename)
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)
    
    # Create console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    
    # Add handlers to logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


def main():
    """Main function to run the file system watcher."""
    print("=" * 60)
    print("🤖 Atlas FileSystem Watcher v1.0 - Bronze Tier")
    print("   Monitoring Inbox for new files...")
    print("   Press Ctrl+C to stop")
    print("=" * 60)
    
    # Define directory paths relative to the script location
    # Since the script is in AI_Employee_Vault, the vault root is the current directory
    vault_root = Path(__file__).parent  # This is the AI_Employee_Vault directory
    inbox_dir = vault_root / "Inbox"
    needs_action_dir = vault_root / "Needs_Action"
    processing_dir = vault_root / "Processing"  # Will be created as needed
    logs_dir = vault_root / "Logs"
    
    # Create directories if they don't exist
    inbox_dir.mkdir(parents=True, exist_ok=True)
    
    # Setup logging
    logger = setup_logging(logs_dir)
    
    # Create event handler
    event_handler = InboxHandler(
        inbox_dir=str(inbox_dir),
        needs_action_dir=str(needs_action_dir),
        processing_dir=str(processing_dir),
        logs_dir=str(logs_dir)
    )
    
    # Create observer
    observer = Observer()
    observer.schedule(event_handler, str(inbox_dir), recursive=False)
    
    try:
        # Start the observer
        observer.start()
        logger.info("Atlas FileSystem Watcher started successfully")
        logger.info(f"Monitoring directory: {inbox_dir}")
        
        # Keep the script running
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received. Shutting down...")
            print("\n🛑 Shutting down Atlas FileSystem Watcher...")
    except Exception as e:
        logger.error(f"Unexpected error in main: {str(e)}")
        logger.debug(traceback.format_exc())
        print(f"Error: {str(e)}")
    finally:
        # Stop the observer
        observer.stop()
        observer.join()
        logger.info("Atlas FileSystem Watcher stopped")


if __name__ == "__main__":
    main()