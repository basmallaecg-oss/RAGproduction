import sys, os
sys.path.insert(0, '.')
from dotenv import load_dotenv
load_dotenv(override=True)

import config
print("Embedding model :", config.DEFAULT_EMBEDDING_MODEL)
print("LLM model       :", config.DEFAULT_LLM_MODEL)
print("Reranking       :", config.ENABLE_RERANKING)
cfg = config.EMBEDDING_MODELS[config.DEFAULT_EMBEDDING_MODEL]
print("Provider        :", cfg["provider"])
print("Dimension       :", cfg["dimension"])
print()
print("Config OK")
