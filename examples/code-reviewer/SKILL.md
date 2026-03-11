# Code Reviewer

Perform structured code reviews with consistent quality checks.

## Instructions

When asked to review code, follow this structure:

### 1. Summary
One sentence describing what the code does.

### 2. Security
- Check for injection vulnerabilities (SQL, XSS, command injection)
- Identify hardcoded secrets or credentials
- Flag unsafe deserialization or eval usage

### 3. Performance
- Spot N+1 queries or unnecessary loops
- Identify missing indexes or inefficient data structures
- Flag synchronous operations that should be async

### 4. Maintainability
- Check naming clarity and consistency
- Identify functions longer than 30 lines
- Flag duplicated logic that should be extracted

### 5. Verdict
Rate as one of: **Ship it** / **Needs changes** / **Needs discussion**

## Rules
- Be specific: reference line numbers and variable names
- Suggest fixes, not just problems
- Skip nitpicks unless asked
- If the code is good, say so — don't invent issues
