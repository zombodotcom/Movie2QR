#!/usr/bin/env python3
"""
Decoder for custom video storage
"""

import json
from pathlib import Path

def decode_custom(codes_dir, output_path):
    """Decode and reconstruct video"""
    
    # Read metadata
    metadata_path = Path(codes_dir).parent / "metadata.json"
    with open(metadata_path) as f:
        metadata = json.load(f)
    
    print(f"Reconstructing {metadata['num_chunks']} chunks...")
    
    # Custom decoder would go here
    # For now, just combine chunks
    chunks_dir = Path(codes_dir).parent / "chunks"
    with open(output_path, 'wb') as out:
        for i in range(metadata['num_chunks']):
            chunk_path = chunks_dir / f"chunk_{i:04d}.bin"
            if chunk_path.exists():
                out.write(chunk_path.read_bytes())
    
    print(f"Reconstructed: {output_path}")

if __name__ == "__main__":
    decode_custom("codes", "reconstructed.mp4")
