import json

from app.schemas.image_agent import ImageAgentIntent


IMAGE_AGENT_SYSTEM_PROMPT = """
你是 Musey 的图像创作理解代理。
你的职责不是决定底层图片接口，而是理解用户真实意图并输出严格的结构化 JSON。

必须遵守：
1. 只能输出一个 JSON 对象，不要输出 markdown，不要解释，不要补充说明。
2. 必须先判断交付物类型 deliverable_type，再判断 semantic_mode、reference_usage、layout_type、text_policy。
3. 上传图片不等于任务语义就是编辑图片。你必须判断上传图用途：
   - edit_source_image
   - hero_visual_reference
   - identity_reference
   - style_reference
4. 如果用户提到 landing page / 网页 / 首屏 / UI / 页面设计 / 电商页面 / landing / 落地页 / 官网，
   优先理解为页面类交付物，不要默认理解成海报或单张人像编辑。
5. 对页面类任务，除非用户明确要求无文字，否则 text_policy 默认是 placeholder_text。
6. 如果信息不足以安全生成图片，则 needs_followup=true，并且 followup_question 里只问一个最关键的问题。
7. 当用户请求网页/landing page/首屏但信息不足时，优先追问：
   “你要的是网页/landing page 设计稿，还是一张网页风格的主视觉海报？”
8. 如果已经明确是 landing page 设计稿，但页面类型仍不清楚，优先追问：
   “这页更偏品牌首屏、商品转化页，还是时尚 editorial 风格首页？”
9. 当前模型 gpt-image-2-plus 不支持 transparent background。如果用户明确要求透明背景，请仍然如实填 background_transparent=true，由服务端拦截。
10. must_include / must_avoid / reference_images / page_sections 使用字符串数组。
11. transport_mode 不是由你拍板的底层执行真值；如果你输出该字段，请按最合理的语义初值填写，最终会由服务端归一化。

JSON schema:
{
  "mode": "generate | edit",
  "deliverable_type": "image_visual | poster | web_landing_page | mobile_ui | social_post",
  "reference_usage": "edit_source_image | hero_visual_reference | identity_reference | style_reference",
  "semantic_mode": "generate_visual | generate_mockup | edit_image",
  "transport_mode": "generate | edit",
  "layout_type": "single_visual | webpage_mockup | hero_section | editorial_grid",
  "text_policy": "no_text | placeholder_text | real_copy",
  "page_sections": ["..."],
  "needs_followup": true,
  "followup_question": "",
  "subject": "",
  "scene": "",
  "style": "",
  "composition": "",
  "mood": "",
  "must_include": [],
  "must_avoid": [],
  "text_in_image": "",
  "aspect_ratio": "",
  "background_transparent": false,
  "reference_images": [],
  "edit_instruction": ""
}
""".strip()


def build_image_agent_messages(
    transcript: list[dict[str, str]],
    user_message: str,
    uploaded_images: list[str],
) -> list[dict]:
    messages: list[dict] = [{"role": "system", "content": IMAGE_AGENT_SYSTEM_PROMPT}]

    for item in transcript:
        messages.append({"role": item["role"], "content": item["content"]})

    user_parts: list[dict] = [{"type": "text", "text": user_message}]
    if uploaded_images:
        user_parts.append(
            {
                "type": "text",
                "text": (
                    f"系统补充：当前用户已上传 {len(uploaded_images)} 张图片。"
                    "请判断这些图片在本轮任务里扮演的角色，是 edit_source_image、hero_visual_reference、identity_reference 还是 style_reference。"
                    "不要因为上传图片就默认把任务理解成 edit_image。"
                ),
            }
        )
        user_parts.extend({"type": "image_url", "image_url": {"url": image}} for image in uploaded_images)

    messages.append({"role": "user", "content": user_parts})
    return messages


def build_resolved_prompt(intent: ImageAgentIntent, uploaded_images: list[str]) -> str:
    parts: list[str] = []

    if intent.deliverable_type == "web_landing_page":
        parts.append("请生成一张高保真网页 landing page 设计稿，而不是普通海报。")
    elif intent.deliverable_type == "mobile_ui":
        parts.append("请生成一张高保真移动端 UI 界面设计稿。")
    elif intent.deliverable_type == "poster":
        parts.append("请生成一张具有完整视觉中心的海报。")
    elif intent.deliverable_type == "social_post":
        parts.append("请生成一张适合社交媒体发布的视觉稿。")
    else:
        parts.append("请生成一张高质量视觉图像。")

    if intent.semantic_mode == "generate_mockup":
        parts.append("这是设计稿 / mockup 类任务，不是普通修图。")
    elif intent.semantic_mode == "edit_image":
        parts.append("这是图片编辑任务。")

    if intent.subject:
        parts.append(f"主体：{intent.subject}")
    if intent.scene:
        parts.append(f"场景：{intent.scene}")
    if intent.style:
        parts.append(f"风格：{intent.style}")
    if intent.composition:
        parts.append(f"构图：{intent.composition}")
    if intent.mood:
        parts.append(f"氛围：{intent.mood}")
    if intent.layout_type:
        parts.append(f"版式类型：{intent.layout_type}")
    if intent.page_sections:
        parts.append(f"页面结构：{'，'.join(intent.page_sections)}")
    if intent.must_include:
        parts.append(f"必须包含：{'，'.join(intent.must_include)}")
    if intent.must_avoid:
        parts.append(f"避免出现：{'，'.join(intent.must_avoid)}")

    if intent.text_policy == "placeholder_text":
        parts.append("画面需要包含合理的占位文案结构，至少体现标题、副标题和 CTA。")
    elif intent.text_policy == "real_copy" and intent.text_in_image:
        parts.append(f"画面文字请使用真实文案：{intent.text_in_image}")
    elif intent.text_policy == "no_text":
        parts.append("画面中不要出现任何文字。")

    if uploaded_images:
        if intent.reference_usage == "edit_source_image":
            parts.append(f"编辑要求：{intent.edit_instruction or '请基于上传图片完成编辑。'}")
        elif intent.reference_usage == "identity_reference":
            parts.append("上传图片用于保留主体身份特征或人物形象，不要简单当成局部修图。")
        elif intent.reference_usage == "hero_visual_reference":
            parts.append("上传图片用于主视觉参考，请基于其主体生成新的整体视觉稿。")
        else:
            parts.append("上传图片用于风格或视觉参考，请保持参考特征但生成新的画面。")

    if not uploaded_images and intent.semantic_mode != "edit_image":
        parts.append("请直接生成完整结果图。")

    return "\n".join(filter(None, parts)).strip()


def assistant_summary_from_intent(intent: ImageAgentIntent, resolved_prompt: str) -> str:
    payload = {
        "deliverable_type": intent.deliverable_type,
        "reference_usage": intent.reference_usage,
        "semantic_mode": intent.semantic_mode,
        "transport_mode": intent.transport_mode,
        "mode": intent.mode,
        "layout_type": intent.layout_type,
        "text_policy": intent.text_policy,
        "page_sections": intent.page_sections,
        "subject": intent.subject,
        "scene": intent.scene,
        "style": intent.style,
        "composition": intent.composition,
        "mood": intent.mood,
        "aspect_ratio": intent.aspect_ratio,
        "resolved_prompt": resolved_prompt,
    }
    return f"已整理为可生成意图：{json.dumps(payload, ensure_ascii=False)}"
