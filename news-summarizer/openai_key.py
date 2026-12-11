from config import Config

key = Config.OPENAI_API_KEY
print("length:", len(key))
print("starts with:", key[:7])
print("ends with:", key[-4:])
print("has whitespace/quotes:", key != key.strip().strip('"').strip("'"))