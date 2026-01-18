#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Example: Using BaseClientHandle for custom message handling

Demonstrates how to inherit from BaseClientHandle to implement
custom message processing from own stdin.
"""

import sys
import threading
import time
import io
from typing import Optional, Dict

sys.path.insert(0, r'E:\create\pymodule\pypipe')

from pipe_stream.base import BaseClientHandle
from pipe_stream import client, worker


class MessageClient(BaseClientHandle):
    """Client with custom message handling.
    
    Processes messages from stdin with custom logic.
    """
    
    def __init__(self):
        """Initialize the message client."""
        handle = client.create_client()
        super().__init__(handle)
        self.message_count = 0
        self.stdin_count = 0
    
    def on_message(self, pipe_name: str, message: bytes,
                   metadata: Optional[Dict[str, int]], 
                   stats: Dict[str, int]) -> None:
        """Handle messages with pipe-specific routing."""
        self.message_count += 1
        
        if pipe_name == 'stdin':
            self.stdin_count += 1
            # Strip \r\n
            message = message.rstrip(b'\r\n')
            print(f"[STDIN #{self.stdin_count}] {message.decode('utf-8', errors='replace')}", 
                  file=sys.stdout)
        else:
            print(f"[{pipe_name}] {message}", file=sys.stdout)


def write_test_messages_to_stdin(fake_stdin):
    """Write test messages to a fake stdin."""
    time.sleep(0.2)
    
    messages = [
        b"Message 1: Hello from stdin\n",
        b"Message 2: Processing data...\n",
        b"Message 3: Task completed\n",
        b"Message 4: Ready for next task\n",
    ]
    
    for msg in messages:
        fake_stdin.write(msg)
        fake_stdin.flush()
        time.sleep(0.2)


def main():
    """Example usage of MessageClient."""
    print("=== MessageClient Example ===\n", file=sys.stderr)
    
    # Create a pipe to simulate stdin
    import os
    read_fd, write_fd = os.pipe()
    
    # Create file objects
    fake_stdin = os.fdopen(write_fd, 'wb', buffering=0)
    stdin_reader = os.fdopen(read_fd, 'rb', buffering=0)
    
    # Create message client
    msg_client = MessageClient()
    print("Created message client", file=sys.stderr)
    
    # Attach worker to stdin with delimiter parser
    parser_config = worker.create_delimiter_parser(b'\n')
    msg_client.attach_worker('stdin', parser_config, stdin_reader)
    print("Attached worker to stdin\n", file=sys.stderr)
    
    # Start thread to write messages
    writer_thread = threading.Thread(target=write_test_messages_to_stdin, args=(fake_stdin,))
    writer_thread.start()
    
    # Wait for writer to complete
    writer_thread.join()
    
    # Close write end to signal EOF to reader
    fake_stdin.close()
    
    # Give worker time to process remaining messages and exit
    time.sleep(0.5)
    
    # Cleanup is automatic - no need to call detach_worker
    # The destructor will handle it with a warning if needed
    
    # Close read end
    try:
        stdin_reader.close()
    except:
        pass
    
    print(f"\n=== Statistics ===", file=sys.stderr)
    print(f"Total messages: {msg_client.message_count}", file=sys.stderr)
    print(f"STDIN messages: {msg_client.stdin_count}", file=sys.stderr)
    print(f"\nDone!", file=sys.stderr)


if __name__ == '__main__':
    main()
