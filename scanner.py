import os
import re
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter

import sys

# Provide a default path for Windows. The user might need to change this.
if sys.platform.startswith('win'):
    pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def parse_bill_image(image_path):
    """
    Reads an image of a bill and attempts to extract line items using Tesseract OCR.
    Returns a list of dictionaries representing the extracted items.
    Format: [{"product_code": "", "name": "", "quantity": 1, "price": 0.0}]
    """
    items = []
    
    if not os.path.exists(image_path):
        return items

    try:
        # Open and pre-process image for better OCR
        img = Image.open(image_path)
        img = img.convert('L') # grayscale
        img = img.filter(ImageFilter.MedianFilter())
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2)
        
        # Run OCR
        text = pytesseract.image_to_string(img)
        
        # Parse text (Very basic parsing strategy)
        # We will look for lines that contain a number (quantity/price)
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Basic heuristic: look for numbers that could be prices or quantities
            # This is a naive regex matching a word followed by numbers
            # A real-world OCR would need more robust parsing.
            # Example line: "Gold Ring 2 5000"
            parts = re.split(r'\s+', line)
            
            numbers = []
            words = []
            
            for part in parts:
                # Remove common noise
                clean_part = re.sub(r'[^\w\.]', '', part)
                if not clean_part:
                    continue
                    
                if re.match(r'^\d+(\.\d+)?$', clean_part):
                    numbers.append(float(clean_part))
                else:
                    words.append(part)
                    
            if numbers and words:
                name = " ".join(words)
                # If we have at least two numbers, assume last is price, second to last is qty
                if len(numbers) >= 2:
                    qty = int(numbers[-2])
                    price = float(numbers[-1])
                elif len(numbers) == 1:
                    qty = 1
                    price = float(numbers[0])
                else:
                    continue
                    
                items.append({
                    "product_code": f"SCANNED_{len(items)+1}", # Placeholder
                    "name": name[:50],
                    "quantity": max(1, qty),
                    "price": price
                })
                
        return items
    except Exception as e:
        print(f"OCR Error: {e}")
        return []
