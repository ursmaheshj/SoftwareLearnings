import random


# ----------- LLM and PromptTemplate Components Created by Langchain team
class NakliLLM:
    def __init__(self):
        print("LLM created")

    def predict(self,prompt):
        ouputs = ['AI is artificial intelligence','Today is monday',
                  'Trees provide oxygen','Global warming is happening']
        return {'response':random.choice(ouputs)}

class NakliPromptTemplate:
    def __init__(self,template,input_variables):
        self.template = template
        self.input_variables = input_variables
    def format(self,input_dict):
        return self.template.format(**input_dict)

nakliprompt = NakliPromptTemplate(
    template="Write a {length} article on {topic}",
    input_variables=['length','topic']
)
naklillm = NakliLLM()
# ----------------- Earlier Normal way of running LLMs
# prompt = nakliprompt.format({'length':'short','topic':'cricket'})
# result = naklillm.predict(prompt)
# print(result)

# ----------------- Langchain thought of helping developers by creating chain classes to skip writing above code
class NakliLLMPromptChain:
    def __init__(self,llm,prompt):
        self.llm = llm
        self.prompt = prompt
    def run(self,input_dict):
        finalprompt = self.prompt.format(input_dict)
        result = self.llm.predict(finalprompt)
        return result['response']

naklichain = NakliLLMPromptChain(naklillm,nakliprompt)
result = naklichain.run({'length':'short','topic':'cricket'})
print(result)

# Prebuilt chains like LLMChain, RetrievalQA, SequentialChain were fixed, opaque units — you couldn't take one chain's output and pipe it into another model call without writing your own glue.
# Every new combination of components (retriever + prompt + model + parser, etc.) required a brand-new chain class, leading to 50+ chain classes with no uniform pattern.
# Each chain had its own I/O shape, streaming logic, and async support — no shared interface, so swapping a model or adding streaming meant rewriting the chain.
# The root problem: components underneath (prompts, LLMs, retrievers) had incompatible method names and shapes, so glue code was the only way to connect them.
# The Runnable interface fixed this by giving every component the same invoke/stream/batch contract, so you compose freely with | and the result is itself a Runnable — no more one-class-per-use-case.