# # Utility for counting tokens using tiktoken (OpenAI tokenizer)
# # Requires: pip install tiktoken
# import tiktoken

# def count_tokens(messages, model="gpt-4o"):
#     """
#     Counts the number of tokens in a list of messages (OpenAI chat format).
#     messages: List[dict] with 'role' and 'content'.
#     model: Model name (default: gpt-4o)
#     Returns: int (token count)
#     """
#     enc = tiktoken.encoding_for_model(model)
#     tokens_per_message = 3  # OpenAI chat format: role+content+metadata
#     tokens_per_name = 1
#     num_tokens = 0
#     for message in messages:
#         num_tokens += tokens_per_message
#         for key, value in message.items():
#             num_tokens += len(enc.encode(str(value)))
#             if key == "name":
#                 num_tokens += tokens_per_name
#     num_tokens += 3  # every reply is primed with <im_start>assistant
#     return num_tokens
