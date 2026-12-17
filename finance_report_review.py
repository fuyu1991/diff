"""
金融文档合规性审查shizhan
"""
from dotenv import load_dotenv
load_dotenv()
import os
from openai import OpenAI
from finance_census.prompt import prompt
client = OpenAI(
    base_url=os.getenv("ARK_BASE_URL"),
    api_key=os.environ.get("ARK_API_KEY"),
)
print("----- 开始并行分块审查 -----")
def get_chunked_document_risk(idx: int,chunk_document :str)->str:
    try:
        completion = client.chat.completions.create(
            model="doubao-seed-2-1-lite-260915",
            messages=[
                {"role": "user", "content": prompt.format(chunk_document)},
            ],
            temperature=0.5,
            top_p=0.95,
            timeout=180,
            extra_body={
                "thinking": {
                    "type": "disabled",  # 不使用深度思考能力
                }
            }
        )
        result=completion.choices[0].message.content
        # print("检查点:",result)
    except Exception as e:
        print(f"遇到报错:{e}")
        result="生成出错"
    return idx,result

#%%
import concurrent.futures
# ===================== 配置区 =====================
TARGET_CHARS = 3000
MAX_WORKERS = 6
OUTPUT_FILE= "../risk_report.txt"
from function_utils import split_by_natural_paragraph
def main():
    with open("2026年金融业监管处罚与合规风险分析报告.txt", "r", encoding="utf-8") as f:
        full_text=f.read()
    print("full_text:",full_text)
    chunks = split_by_natural_paragraph(full_text.strip(), TARGET_CHARS)
    print(f"总字符：{len(full_text)}，分片数量：{len(chunks)}")
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = []
        for idx, chunk_text in enumerate(chunks):
            futures.append(executor.submit(get_chunked_document_risk, idx, chunk_text))
        for fut in concurrent.futures.as_completed(futures):
            idx, text = fut.result()
            results.append((idx, text))

    results.sort(key=lambda x: x[0])
    final = "\n".join(txt for _, txt in results)
    print("审核后汇总文档:\n", final)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(final)
    print(f"✅ 审核结果写入：{OUTPUT_FILE}")

if __name__ == "__main__":
    main()

#%%
