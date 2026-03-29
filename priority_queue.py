import heapq
import threading
from typing import Any, List, Tuple

class URLPriorityQueue:
    """
    A thread-safe priority queue for URLs.
    Lower priority value means higher urgency (min-heap structure).
    """
    def __init__(self):
        self._queue: List[Tuple[int, Any, str]] = []
        self._counter = 0
        self._lock = threading.Lock()

    def push(self, url: str, priority: int = 0):
        """
        Add a URL to the priority queue.
        
        Args:
            url (str): The URL to add.
            priority (int): The priority of the URL. Lower value means higher urgency.
        """
        with self._lock:
            # The counter ensures stable sorting when priorities are equal 
            # and prevents comparison errors between complex URL objects if they were used.
            heapq.heappush(self._queue, (priority, self._counter, url))
            self._counter += 1

    def pop(self) -> str:
        """
        Remove and return the URL with the highest priority (lowest integer value).
        
        Returns:
            str: The extracted URL.
            
        Raises:
            IndexError: If the queue is empty.
        """
        with self._lock:
            if not self._queue:
                raise IndexError("pop from an empty priority queue")
            _, _, url = heapq.heappop(self._queue)
            return url

    def is_empty(self) -> bool:
        """
        Check if the priority queue is empty.
        
        Returns:
            bool: True if empty, False otherwise.
        """
        with self._lock:
            return len(self._queue) == 0

    def __len__(self) -> int:
        """
        Get the current number of URLs in the priority queue.
        """
        with self._lock:
            return len(self._queue)
