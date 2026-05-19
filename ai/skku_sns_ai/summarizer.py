def summarize_notice(title: str, content: str) -> str:
    clean_title = " ".join(title.split())
    clean_content = " ".join(content.split())
    first_sentence = clean_content.split(".")[0].strip()
    if not first_sentence:
        first_sentence = clean_title
    return f"{clean_title}\n{first_sentence[:90]}"
