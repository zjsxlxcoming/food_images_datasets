# 阶段二：基于多尺度 Tokens 注入的小目标感知增强方法

```mermaid
flowchart TD
    A["原始高清 RGB 图像"] --> B["全图预处理"]
    A --> C["多尺度 Pixel Encoder"]
    subgraph S1["原始参考图像编码分支（冻结）"]
        B --> D["VAE Encoder"]
        D --> E["Latent Packing"]
        E --> F["Reference Projection"]
        F --> G["全局 Reference Tokens"]
    end
    subgraph S2["多尺度细节增强分支（可训练）"]
        C --> H["1/4 尺度特征"]
        C --> I["1/8 尺度特征"]
        C --> J["1/16 尺度特征（可选）"]
        H --> K["局部特征筛选"]
        I --> K
        J -.-> K
        K --> L["Token 投影与尺度嵌入"]
        L --> M["坐标对齐与位置编码"]
        M --> N["局部细节 Tokens"]
    end
    G --> O["沿参考序列维拼接"]
    N --> O
    O --> P["增强后的 Reference Tokens"]
    Q["消除指令"] --> R["Text Encoder"]
    R --> S["FLUX.3 DiT"]
    P --> S
    T["带噪目标 Latent 与时间步"] --> S
    S --> U["目标速度预测"]
    U --> V["迭代去噪（推理）"]
    V --> W["原始 VAE Decoder"]
    W --> X["消除结果"]
    U -.-> Y["Flow Matching Loss"]
    AA["消除后 GT 与噪声目标"] -.-> Y
    Z["小人物实例 Mask"] -.-> AB["小目标区域加权 Loss（可选）"]
    U -.-> AB
    AA -.-> AB
    classDef added fill:#d8efdb,stroke:#47975a,color:#222
    classDef fusion fill:#ffdfad,stroke:#d97706,color:#222
    classDef backbone fill:#dbeafe,stroke:#5286c5,color:#222
    classDef loss fill:#fce0e0,stroke:#d97777,color:#222
    class C,H,I,J,K,L,M,N added
    class O,P fusion
    class S backbone
    class Y,AB loss
```

绿色表示新增的特征提取和投影分支，橙色表示条件融合，蓝色表示生成主干，红色虚线表示训练监督。首轮冻结原模型和已有 LoRA，仅训练新增分支。小目标区域加权损失作为独立消融，阶段一 Decoder Adapter 关闭。

参见 [训练说明](base2083_stage2_multiscale_tokens.md)。本图为待验证的改造方案。
