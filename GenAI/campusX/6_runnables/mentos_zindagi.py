import random
from abc import ABC,abstractmethod

class Runnable(ABC):
    @abstractmethod
    def invoke(input_data):
        pass

class NakliLLM(Runnable):
    def __init__(self):
        print("LLM created")
    def LLMhelper(self,l1: str, l2: str) -> bool:
        return bool(set(l1.lower().split()) & set(l2.lower().split()))
    def invoke(self,prompt):
        outputs = ['AI is artificial intelligence','Today is monday',
                  'Trees provide oxygen','Global warming is happening']
        for output in outputs:
            if self.LLMhelper(output,prompt):
                return {'response':output}
        return {'response':"Could you please repeat your query"}
    
    def predict(self,prompt):
        print("deprecated:This was used in aam zindagi")
        ouputs = ['AI is artificial intelligence','Today is monday',
                    'Trees provide oxygen','Global warming is happening']
        return {'response':random.choice(ouputs)}

class NakliPromptTemplate(Runnable):
    def __init__(self,template,input_variables):
        self.template = template
        self.input_variables = input_variables
    def invoke(self,input_dict):
        return self.template.format(**input_dict)
    def format(self,input_dict):
        print("deprecated:This was used in aam zindagi")
        return self.template.format(**input_dict)

class StrParser(Runnable):
    def __init__(self):
        pass
    def invoke(self,input_data):
        return input_data['response']
    
class RunnableConnector(Runnable):
    def __init__(self,runnable_list):
        self.runnable_list = runnable_list
    def invoke(self,input_data):
        for runnable in self.runnable_list:
            input_data = runnable.invoke(input_data)
        return input_data

nakliprompt = NakliPromptTemplate(
    template="Write a {length} article on {topic}",
    input_variables=['length','topic']
)
naklillm = NakliLLM()
strparser = StrParser()
chain = RunnableConnector([nakliprompt,naklillm,strparser])

result = chain.invoke({'length':'short','topic':'AI'})
print(result)