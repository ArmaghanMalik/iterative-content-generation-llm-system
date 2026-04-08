import os
import requests
import time
from app.config import GROQ_API_KEY

def query_hf(prompt: str, max_retries=3, timeout=30) -> str:
    """
    Query HuggingFace Inference API

    Args:
        prompt: The input prompt
        max_retries: Number of retry attempts on failure
        timeout: Request timeout in seconds
    
    Returns:
        Generated text as string
    
    Raises:
        Exception: If API call fails after retries
    """
    API_URL = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}",
               "Content-Type": "application/json"
               }
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt}
        ],
         "temperature": 0.7,
        "max_tokens": 1000

        # "inputs": prompt, 
        # "parameters": {
        #     "max_nex_tokens": 1000,
        #     "temperature: 0.7,"
        #     "return_full_text": False # Only return generated text, not prompt
        # },
        # "options": {
        #     "use_cache": False,
        #     "wait_for_model": True # Wait if model is loading
        #     }
    }

    for attempt in range(max_retries):
        try:
            resp = requests.post(API_URL, json=payload, headers=headers, timeout=timeout)

            #Check for HTTP errors
            if resp.status_code >= 400:
                try:
                    err = resp.json()
                except:
                    err = resp.text
                raise Exception(f"Groq API rejected request: {resp.status_code} {err}")

            if resp.status_code==503:
                #Model is loading, wait and retry
                print(f"Model loading... waiting 10s (attempt {attempt + 1}/{max_retries})")
                time.sleep(10)
                continue
            if resp.status_code==401:
                raise Exception("Inavlid HuggingFace API key")
            
            if resp.status_code==429:
                raise Exception("Rate limit exceede. Please wait and try again")
            
            resp.raise_for_status()

            #Parse respose
            result = resp.json()


            if "choices" in result and len(result["choices"]) > 0:
                return result["choices"][0]["message"]["content"].strip()
            else:
                raise Exception(f"Unexpected response format: {result}")

        except requests.exceptions.Timeout:
            print(f"Request timeout (attempt {attempt + 1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(5)
                continue
            else:
                raise Exception("Groq API timeout after multiple retries")

        except requests.exceptions.RequestException as e:
            print(f"Request error: {e} (attempt {attempt + 1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(5)
                continue
            else:
                raise Exception(f"Groq API request failed: {str(e)}")

    raise Exception("Failed to get response from Groq after maximum retries")
    #         #Handle different respose formats
    #         if isinstance(result, list) and len(result) >0:
    #             #standard format:
    #             if isinstance(result[0], dict) and "generated_text" in result[0]:
    #                 generated = result[0]["generated_text"]
    #                 #Remove the prompt if its included
    #                 if generated.startswith(prompt):
    #                     generated = generated[len(prompt):].strip()
    #                 return generated
    #             else:
    #                 raise Exception(f"Unexpected response format: {result}")
    #         elif isinstance(result, dict):
    #             # Some models return dict directly
    #             if "generated_text" in result:
    #                 return result["generated_text"]
    #             elif "error" in result:
    #                 raise Exception(f"HuggingFace API error: {result['error']}")
    #             else:
    #                 raise Exception(f"Unexpected response format: {result}")
            
    #         else:
    #             raise Exception(f"Unexpected response type: {type(result)}")
        
    #     except requests.exceptions.Timeout:
    #         print(f"Request timeout (attempt {attempt + 1}/{max_retries})")
    #         if attempt < max_retries - 1:
    #             time.sleep(5)
    #             continue
    #         else:
    #             raise Exception("HuggingFace API timeout after multiple retries")
        
    #     except requests.exceptions.RequestException as e:
    #         print(f"Request error: {e} (attempt {attempt + 1}/{max_retries})")
    #         if attempt < max_retries - 1:
    #             time.sleep(5)
    #             continue
    #         else:
    #             raise Exception(f"HuggingFace API request failed: {str(e)}")
    
    # raise Exception("Failed to get response from HuggingFace after maximum retries")

def query_hf_with_system(system_prompt: str, user_prompt: str) -> str:
    """
    Query Groq with system + user prompt.
    """
    combined_prompt = f"{system_prompt}\n\n{user_prompt}"
    return query_hf(combined_prompt)

# def query_hf_with_system(system_prompt: str, user_prompt: str) -> str:
#     """
#     Query HF with system + user prompt (for models that support it).
#     Falls back to combining them if model doesn't support system prompts.
#     """
#     combined_prompt = f"{system_prompt}\n\n{user_prompt}"
#     return query_hf(combined_prompt) 

