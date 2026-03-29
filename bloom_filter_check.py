import math
import hashlib


class BloomFilter:
    def __init__(self, items_count, fp_prob):
        """
        items_count: int, expected number of items to store
        fp_prob: float, false positive probability in decimal
        """
        self.fp_prob = fp_prob
        self.size = self.get_size(items_count, fp_prob)
        #print(f"Size of bit array: {self.size}")
        self.hash_count = self.get_hash_count(self.size, items_count)
        #print(f"Number of hash functions: {self.hash_count}")
        # Using a bytearray as a bit array to minimize external dependencies.
        # math.ceil(size / 8) gives the required number of bytes.
        self.bit_array = bytearray(math.ceil(self.size / 8))
        #print(f"Bit array: {self.bit_array}")
        self.items_added = 0

    @classmethod
    def get_size(cls, n, p):
        """
        Return the size of bit array (m) to used using formula:
        m = -(n * lg(p)) / (lg(2)^2)
        """
        m = -(n * math.log(p)) / (math.log(2)**2)
        return int(m)

    @classmethod
    def get_hash_count(cls, m, n):
        """
        Return the hash function(k) to be used using formula:
        k = (m/n) * lg(2)
        """
        k = (m / n) * math.log(2)
        return int(k)

    def add(self, item):
        """Add an item to the bloom filter."""
        # If the item is already in the filter, it could be a false positive padding
        if item in self:
            return

        for i in range(self.hash_count):
            # Create a string combining the item and an index to get multiple hash digests
            digest = int(hashlib.md5((item + str(i)).encode('utf-8')).hexdigest(), 16) % self.size
            byte_index = digest // 8
            bit_index = digest % 8
            self.bit_array[byte_index] |= (1 << bit_index)
        
        self.items_added += 1

    def __contains__(self, item):
        """Check if an item might be in the bloom filter.
        Allows using the `in` operator, e.g. `item in bloom_filter`.
        """
        for i in range(self.hash_count):
            digest = int(hashlib.md5((item + str(i)).encode('utf-8')).hexdigest(), 16) % self.size
            byte_index = digest // 8
            bit_index = digest % 8
            # If any corresponding bit is 0, the item is definitely not in the set
            if not (self.bit_array[byte_index] & (1 << bit_index)):
                return False
        return True

    def __len__(self):
        """Return the number of items added to the bloom filter."""
        return self.items_added


'''if __name__ == "__main__":
    bloom_filter = BloomFilter(100, 0.01)
    bloom_filter.add("hello")
    print("hello" in bloom_filter)
    print("world" in bloom_filter)
    print(len(bloom_filter))'''



    



