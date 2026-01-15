# 通过简单的QLoRA微调实现保持文风的小说续写、扩写

本存储库基于Llama-Factory，通过QLoRA实现起点小说作家“俯瞰猫熊”文风的小说续写、扩写任务。

0. 征求作者许可，获取原始文档

1. 数据清洗：删除文档中非内容的meta信息
2. `1section`分章节：用正则表达式切分章节。
   1. 文档中有章节名重复出现两次的情况，正常切分后`2filter`过滤即可（重复的章节名会得到空章节，直接根据长短过滤掉即可）
   2. 文档中第1章（数字）和第二章（汉字）混用，把汉字映射回数字
   3. 手动把明显是误分章的几处纠正
   4. 清洗全角空格
3. `4chunk`切chunk：
   1. 从章首开始累加段落，达到 target_len 后尝试切**，**超过 max_len 强制切
   2. 连续的以引号开头的段落是对话段落，不能切
4. `5next`构造续写数据：
   1. 写system、instruction
   2. 同一章内的前序chunk作为input，后面的chunk作为output。
5. `6summary`构造扩写数据
   1. 先用vllm部署qwen对每一个chunk做summary
      1. vllm serve要手动指定template，关闭qwen3默认的思考模式
      2. 这里要写好规则，限制summary的长度
      3. 避免summary出现代词。比如“他”，“两人”
   2. 写system、instruction，summary作为input，chunk作为output
6. `7mix`混合数据集（稍微让续写多一点），注册到llama-factory的dataset_info.json
7. `LlamaFactory\examples\train_qlora\fukan.yaml`调整训练参数（yaml）：
   1. 因为要用qlora，在这个示例yaml基础上改LlamaFactory/examples/train_qlora/qwen3_lora_sft_bnb_npu.yaml
   2. quantization_bit: 4，quantization_method: bnb，lora_rank选16，lora_alpha: 32，lora_dropout: 0.05，lora_target: q_proj,k_proj,v_proj,o_proj（不对MLP做LoRA，因为要学习的文风主要和注意力相关）
   3. template: qwen3_nothink
   4. 要跑3个epoch，先用单卡per_device_train_batch_size: 1，gradient_accumulation_steps: 8跑一下，看看显存占多少，估算一下继续加，最后用的是两张卡，per_device_train_batch_size: 4 gradient_accumulation_steps: 2，大约40GB显存（应该还能加，不过也就训13分钟所以无所谓了）
8. `LlamaFactory\examples\train_qlora\inference.yaml`用transformers推理。直接加载模型和训好的adapter，然后构造输入message即可。