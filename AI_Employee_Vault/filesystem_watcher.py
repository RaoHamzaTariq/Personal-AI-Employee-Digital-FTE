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
import hashlib
import re


class InboxHandler(FileSystemEventHandler):
    """
    Handles file system events in the Inbox directory.
    When a new file is detected, creates a markdown file in appropriate domain folder
    with YAML frontmatter and moves the original file to Processing/
    """

    def __init__(self, inbox_dir, needs_action_dir, processing_dir, logs_dir, domain_classifier=None):
        super().__init__()
        self.inbox_dir = Path(inbox_dir)
        self.needs_action_dir = Path(needs_action_dir)
        self.processing_dir = Path(processing_dir)
        self.logs_dir = Path(logs_dir)
        self.domain_classifier = domain_classifier  # Domain classifier instance
        self.lock = Lock()  # Thread safety for file operations

        # Track files that are being processed to avoid duplicates
        self.processing_tracker = set()

        # Create all necessary directories if they don't exist
        self.needs_action_dir.mkdir(parents=True, exist_ok=True)
        (self.needs_action_dir / "Personal").mkdir(parents=True, exist_ok=True)
        (self.needs_action_dir / "Business").mkdir(parents=True, exist_ok=True)
        (self.needs_action_dir / "General").mkdir(parents=True, exist_ok=True)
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

    def _classify_domain(self, file_content: str, file_metadata: dict) -> tuple:
        """Classify the domain of a file with confidence scoring"""
        if self.domain_classifier:
            try:
                return self.domain_classifier.classify_content(file_content, file_metadata)
            except Exception as e:
                self.logger.warning(f"Domain classifier error, using fallback: {e}")

        # Fallback domain classification if no classifier
        content_str = file_content.lower() if file_content else ""

        personal_indicators = [
            "family", "personal", "home", "health", "medical", "private",
            "personal_finances", "insurance", "doctor", "appointment"
        ]

        business_indicators = [
            "client", "business", "company", "work", "project", "revenue",
            "sales", "marketing", "invoice", "payment", "customer", "vendor"
        ]

        personal_score = sum(1 for indicator in personal_indicators if indicator in content_str)
        business_score = sum(1 for indicator in business_indicators if indicator in content_str)

        if personal_score > business_score and personal_score > 0:
            return "personal", min(0.7 + (personal_score * 0.1), 0.95)
        elif business_score > personal_score and business_score > 0:
            return "business", min(0.7 + (business_score * 0.1), 0.95)
        else:
            return "general", 0.5  # Uncertain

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

            # Read file content if it's a text file for classification
            file_content = ""
            if file_ext in ['.txt', '.csv', '.json', '.md', '.py', '.js', '.html', '.xml']:
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        file_content = f.read(2000)  # Read first 2000 chars for classification
                except Exception:
                    file_content = ""  # If we can't read it, use empty string

            # Determine domain classification
            domain, confidence = self._classify_domain(file_content, {
                "file_name": file_name,
                "file_size": file_size,
                "file_ext": file_ext,
                "content_preview": file_content[:200]  # First 200 chars for classification
            })

            # Generate unique ID based on timestamp and file hash
            file_hash = hashlib.md5(file_content.encode() if file_content else b"").hexdigest()
            unique_id = f"FILE_{int(time.time() * 1000000)}_{file_hash[:8]}"

            # Determine target directory based on domain
            if domain == "personal":
                target_dir = self.needs_action_dir / "Personal"
            elif domain == "business":
                target_dir = self.needs_action_dir / "Business"
            else:
                target_dir = self.needs_action_dir / "General"

            # Create markdown file in appropriate domain folder with YAML frontmatter
            markdown_filename = f"{unique_id}_{file_name.replace('.', '_')}.md"
            markdown_path = target_dir / markdown_filename

            # Create YAML frontmatter with domain information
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
domain: "{domain}"
confidence: {confidence:.2f}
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
- **Domain:** {domain} (confidence: {confidence:.2f})

## Suggested Actions
- [ ] Review file content
- [ ] Determine appropriate processing steps
- [ ] Assign priority level
- [ ] Plan next actions

## Notes
- Automatically generated by Atlas FileSystem Watcher
- Original file moved to Processing/ directory
- Awaiting human review and approval
- Domain classification: {domain} ({confidence:.2f} confidence)

---
*Generated by Atlas FileSystem Watcher on {current_time}*
"""

            # Write the markdown file
            with open(markdown_path, 'w', encoding='utf-8') as f:
                f.write(markdown_content)

            self.logger.info(f"Created action item: {markdown_path.name} (domain: {domain}, confidence: {confidence:.2f})")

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
    log_filename = f"filesystem_watcher_{datetime.now().strftime('%Y-%m-%d')}.log"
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
    print("🤖 Atlas FileSystem Watcher v2.0 - Silver Tier")
    print("   Monitoring Inbox for new files with domain classification...")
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

    # Try to import and use domain classifier if available
    domain_classifier = None
    try:
        # This would typically come from the orchestrator
        import sys
        sys.path.append(str(vault_root))
        from Skills.Skill_07_DomainClassification import DomainClassifier  # Assuming this is how it's implemented
        domain_classifier = DomainClassifier()
        logger.info("Domain classifier loaded successfully")
    except ImportError:
        logger.info("Domain classifier not available, using fallback classification")
    except Exception as e:
        logger.warning(f"Could not load domain classifier: {e}")

    # Create event handler
    event_handler = InboxHandler(
        inbox_dir=str(inbox_dir),
        needs_action_dir=str(needs_action_dir),
        processing_dir=str(processing_dir),
        logs_dir=str(logs_dir),
        domain_classifier=domain_classifier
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