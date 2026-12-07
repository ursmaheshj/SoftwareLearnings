from langchain_text_splitters import RecursiveCharacterTextSplitter,Language

code = """
class Employee:
    def __init__(self, name, salary):
        self.name = name
        self.salary = salary

    def display(self):
        print(f"Name: {self.name}")
        print(f"Salary: {self.salary}")


class Department:
    def __init__(self, department_name):
        self.department_name = department_name
        self.employees = []

    def add_employee(self, employee):
        self.employees.append(employee)

    def show_employees(self):
        for employee in self.employees:
            employee.display()


def calculate_bonus(salary):
    return salary * 0.10


def main():
    emp1 = Employee("John", 50000)
    emp2 = Employee("Alice", 60000)

    dept = Department("IT")
    dept.add_employee(emp1)
    dept.add_employee(emp2)

    dept.show_employees()

    bonus = calculate_bonus(emp1.salary)
    print("Bonus:", bonus)


main()
"""

pycodesplitter = RecursiveCharacterTextSplitter.from_language(
    language=Language.PYTHON,
    chunk_size = 250,
    chunk_overlap = 0
)

chunks = pycodesplitter.split_text(code)

for i,chunk in enumerate(chunks):
    print(i,"--",chunk)