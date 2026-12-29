from langchain_text_splitters import RecursiveCharacterTextSplitter,Language

md = """
# Employee Management System

This document explains the employee management system.

## Employee Details

Every employee has a name, ID, salary, and department.

### Employee Name

The employee name must be unique within the department.

### Employee Salary

The salary is calculated based on experience and designation.

## Department Management

Departments are used to organize employees.

### Adding Employees

An administrator can add employees to a department.

### Removing Employees

An administrator can remove employees from a department.

## Salary Management

The salary management module calculates monthly salaries and bonuses.
"""

pycodesplitter = RecursiveCharacterTextSplitter.from_language(
    language=Language.MARKDOWN,
    chunk_size = 150,
    chunk_overlap = 20
)

chunks = pycodesplitter.split_text(md)

for i,chunk in enumerate(chunks):
    print(i,"--",chunk)