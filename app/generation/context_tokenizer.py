"""Model vocabulary token counting for explicitly invoked local experiments."""
import inspect
import json
import urllib.request


def load_ollama_token_counter(base_url, model):
    from tokenizers import Tokenizer, Regex, AddedToken, pre_tokenizers
    from tokenizers.models import BPE
    from transformers.convert_slow_tokenizer import TikTokenConverter

    request = urllib.request.Request(base_url.rstrip('/')+'/api/show',
        data=json.dumps(dict(model=model,verbose=True)).encode(), headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=60) as response:
        info=json.load(response)['model_info']
    if info.get('tokenizer.ggml.pre') != 'llama-bpe':
        raise ValueError('Experimental token counter requires the observed llama-bpe vocabulary.')
    vocabulary=info['tokenizer.ggml.tokens']
    merges=[tuple(value.split(' ',1)) for value in info['tokenizer.ggml.merges']]
    tokenizer=Tokenizer(BPE({token:i for i,token in enumerate(vocabulary)},merges,ignore_merges=True))
    # Installed Transformers' Llama/tiktoken conversion pattern, with actual
    # model vocabulary/merges rather than a different model's tokenizer.
    pattern=inspect.signature(TikTokenConverter).parameters['pattern'].default
    tokenizer.pre_tokenizer=pre_tokenizers.Sequence([
        pre_tokenizers.Split(Regex(pattern),behavior='isolated',invert=False),
        pre_tokenizers.ByteLevel(add_prefix_space=False,use_regex=False)])
    tokenizer.add_special_tokens([AddedToken(t,normalized=False,special=True) for t,k in zip(vocabulary,info['tokenizer.ggml.token_type']) if k==3])
    return (lambda text:len(tokenizer.encode(text,add_special_tokens=False).ids)), dict(
        model_context_limit=info['llama.context_length'],vocabulary_size=len(vocabulary),
        tokenizer_pre=info['tokenizer.ggml.pre'],method='Ollama GGUF vocabulary and merges; Transformers Llama BPE pattern')
