"""
简单推理脚本：加载 Qwen3-8B + LoRA 适配器进行对话生成。
参考配置（fukan.yaml）：
- model_name_or_path: Qwen/Qwen3-8B
- adapter_name_or_path: your_save_path/qwen3-8b/lora/sft
- template: qwen3_nothink（通过 chat_template_kwargs 关闭 thinking）
- infer_backend: huggingface
"""

from typing import List, Dict
from pathlib import Path

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, GenerationConfig
from peft import PeftModel


MODEL_PATH = "Qwen/Qwen3-8B"
ADAPTER_PATH = "your_save_path/qwen3-8b/lora/sft"


def load_model(
    model_path: str = MODEL_PATH,
    adapter_path: str = ADAPTER_PATH,
    device_map: str = "auto",
    dtype: str = "bfloat16",
):
    tokenizer = AutoTokenizer.from_pretrained(
        model_path,
        trust_remote_code=True,
    )

    base_model = AutoModelForCausalLM.from_pretrained(
        model_path,
        torch_dtype=getattr(torch, dtype),
        device_map=device_map,
        trust_remote_code=True,
    )

    model = PeftModel.from_pretrained(base_model, adapter_path)
    model.eval()

    return tokenizer, model


def build_prompt(
    tokenizer,
    messages: List[Dict[str, str]],
    add_generation_prompt: bool = True,
):
    """
    使用 chat_template，显式关闭 thinking。
    """
    return tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=add_generation_prompt,
        chat_template_kwargs={"enable_thinking": False},
    )


def generate(
    tokenizer,
    model,
    messages: List[Dict[str, str]],
    max_new_tokens: int = 256,
    temperature: float = 0.7,
    top_p: float = 0.9,
):
    prompt = build_prompt(tokenizer, messages)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

    gen_config = GenerationConfig(
        max_new_tokens=max_new_tokens,
        temperature=temperature,
        top_p=top_p,
        do_sample=True,
    )

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            generation_config=gen_config,
        )

    generated = outputs[0][inputs.input_ids.shape[1]:]
    return tokenizer.decode(generated, skip_special_tokens=True)


def demo():
    tokenizer, model = load_model()

    messages = [
        {"role": "system", "content": "你是起点小说作家俯瞰猫熊，请严格按照俯瞰猫熊的文风进行写作。"},
        {"role": "user", "content": "请续写下面的小说段落。\n\n要求：\n1. 文风、叙事视角、节奏与原文保持高度一致\n2. 自然承接情节，不要重复已有内容\n3. 保持人物性格和世界观一致\n4. 字数约为 800 字更引人注目的是她的脖子上挂着和肤色形成鲜明对比的黑色颈带，坠着银色的六芒星吊坠，因为刚才的跑动而晃来晃去。\n\n虽然确实很可爱，但这个装束出现在日常里多少有点堀凛光了。\n\n形容词意味上。\n\n“我、我难道搞砸了什么吗？”\n\n爱理纱有点不安地捏着裙角，然后转过身掏出手机疯狂地按着屏幕。\n\n“奇怪，5c○上说这是迎接朋友到来的最佳装扮……”\n\n这个打扮为何出现的谜题解开了！\n\n“没有那回事，非常可爱！”\n\n一想到这孩子在网上查询如何接待朋友的事情，就要令人忍不住落泪了。\n\n大家都迈开了脚步，落在最后的李武收回了望着对面那些建筑工人的视线。\n\n星川葵刻意放慢了步子，等他走近时小声问道：“你刚刚好像也一直在看他们？”\n\n“我好像弄明白了当时学校如此快就完成了修复的原因。”\n\n“诶？”\n\n“另外可能是我想多了，但是还是稍微做一下战斗的准备吧，有些不太好的预感。”\n\n魔法少女神情一凛：“明白了。”\n\n进入铁门后，在公馆庭院有个穿着管家服的老人微微向一行人鞠躬：“欢迎各位贵客登门拜访。”\n\n他姿态优雅地掏出了一把柯尔特蟒蛇左轮手枪，瞄准白鸟真衣扣下了扳机。\n\n同好会的会长惊愕得试图捂住不断在衣服上扩散开的红色液体，缓缓地倒在了地上。\n\n白鸟死了。\n\n当然是开玩笑的。\n\n“沙……沙拉酱？不对，这个味道，是真的血？动物的吗？”\n\n真的被吓了一跳的会长撵了撵液体，放到鼻子前嗅了嗅。\n\n“surprise！”爱理纱罕见地露出了得意洋洋的表情，“网上推荐的最佳接待流程第二步，首先要制造足够大的惊讶！”\n\n“小爱，你……莫非是天才？”\n\n除了伱没人会有这种感想！\n\n“这就是李武同学说的战斗吗？”\n\n星川葵的额头上出现了几点冷汗。\n\n“应该不是，但是星川，你应该也发现了，爱理纱这家伙……”\n\n这家伙在得到错误的知识灌输后简直是天然的危险源啊！"},
    ]

    resp = generate(tokenizer, model, messages, max_new_tokens=200)
    print(resp)

if __name__ == "__main__":
    demo()
