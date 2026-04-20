"""
AI Task schemas for request and response.
"""
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


# ==================== Create Task Schemas ====================


class CreateAITaskRequest(BaseModel):
    """Schema for creating AI task - frontend only needs to provide these"""

    model_name: str = Field(default="dify", description="模型名称")
    task_type: str = Field(default="sdp_tryon3", description="任务类型")
    params: Dict[str, Any] = Field(..., description="任务参数")
    biz_type: Optional[str] = Field(None, description="业务类型（可选）")


class CreateAITaskResponseData(BaseModel):
    """Schema for create task response data"""

    task_id: Optional[str] = Field(None, alias="taskId", description="任务ID")
    business_id: Optional[str] = Field(None, alias="businessId", description="业务ID")

    class Config:
        populate_by_name = True


class CreateAITaskResponse(BaseModel):
    """Schema for create task response"""

    successful: bool = Field(..., description="是否请求成功")
    code: int = Field(..., description="状态码")
    message: str = Field(..., description="消息")
    data: Optional[CreateAITaskResponseData] = Field(None, description="响应数据")


# ==================== Query Task Schemas ====================


class QueryAITaskListRequest(BaseModel):
    """Schema for querying AI task list with pagination"""

    model_name: Optional[str] = Field(None, description="模型名称（单个）")
    task_type: Optional[str] = Field(None, description="任务类型（单个）")
    model_name_list: Optional[List[str]] = Field(None, description="模型名称列表（支持多个）")
    task_type_list: Optional[List[str]] = Field(None, description="任务类型列表（支持多个）")
    biz_type: Optional[str] = Field(None, description="业务类型（可选）")
    ne_biz_type_list: Optional[List[str]] = Field(None, description="排除的业务类型列表")
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页数量")


class QueryAITaskResponseData(BaseModel):
    """Schema for query task response data"""

    task_id: Optional[str] = Field(None, alias="taskId", description="任务ID")
    business_id: Optional[str] = Field(None, alias="businessId", description="业务ID")
    model_name: Optional[str] = Field(None, alias="modelName", description="模型名称")
    task_type: Optional[str] = Field(None, alias="taskType", description="任务类型")
    state: Optional[int] = Field(None, description="任务状态：0待执行，1执行中，2成功，3失败，4取消，5超时失败")
    progress: Optional[float] = Field(None, description="进度")
    rank: Optional[int] = Field(None, description="待执行队列排名")
    input_params: Optional[Dict[str, Any]] = Field(None, alias="inputParams", description="输入参数")
    output: Optional[Dict[str, Any]] = Field(None, description="输出结果")
    message: Optional[str] = Field(None, description="信息")
    created_time: Optional[int] = Field(None, alias="createdTime", description="创建时间(13位时间戳)")
    task_start_time: Optional[int] = Field(None, alias="taskStartTime", description="任务开始时间(13位时间戳)")
    task_completion_time: Optional[int] = Field(None, alias="taskCompletionTime", description="任务完成时间(13位时间戳)")

    class Config:
        populate_by_name = True


class QueryAITaskResponse(BaseModel):
    """Schema for query task response"""

    successful: bool = Field(..., description="是否请求成功")
    code: int = Field(..., description="状态码")
    message: str = Field(..., description="消息")
    data: Optional[QueryAITaskResponseData] = Field(None, description="任务数据")


class AITaskListItem(BaseModel):
    """Schema for AI task list item"""

    task_id: str = Field(..., description="任务ID")
    model_name: str = Field(..., description="模型名称")
    task_type: str = Field(..., description="任务类型")
    biz_type: Optional[str] = Field(None, description="业务类型")
    # AI service details
    state: Optional[int] = Field(None, description="任务状态：0待执行，1执行中，2成功，3失败，4取消，5超时失败")
    progress: Optional[float] = Field(None, description="进度")
    input_params: Optional[Dict[str, Any]] = Field(None, description="输入参数")
    output: Optional[Dict[str, Any]] = Field(None, description="输出结果")
    message: Optional[str] = Field(None, description="信息")


class QueryAITaskListResponseData(BaseModel):
    """Schema for query task list response data"""

    items: List[AITaskListItem] = Field(default_factory=list, description="任务列表")
    total: int = Field(..., description="总数")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页数量")


class QueryAITaskListResponse(BaseModel):
    """Schema for query task list response"""

    success: bool = Field(..., description="是否成功")
    data: QueryAITaskListResponseData = Field(..., description="响应数据")


# ==================== List All Tasks Schemas (No Pagination) ====================


class ListAllAITasksRequest(BaseModel):
    """Schema for listing all AI tasks without pagination"""

    model_name: Optional[str] = Field(None, description="模型名称（单个）")
    task_type: Optional[str] = Field(None, description="任务类型（单个）")
    model_name_list: Optional[List[str]] = Field(None, description="模型名称列表（支持多个）")
    task_type_list: Optional[List[str]] = Field(None, description="任务类型列表（支持多个）")
    biz_type: Optional[str] = Field(None, description="业务类型（可选）")
    ne_biz_type_list: Optional[List[str]] = Field(None, description="排除的业务类型列表")


class ListAllAITasksResponseData(BaseModel):
    """Schema for list all tasks response data (no pagination)"""

    items: List[AITaskListItem] = Field(default_factory=list, description="任务列表")
    total: int = Field(..., description="总数")


class ListAllAITasksResponse(BaseModel):
    """Schema for list all tasks response (no pagination)"""

    success: bool = Field(..., description="是否成功")
    data: ListAllAITasksResponseData = Field(..., description="响应数据")


# ==================== Task State Enum ====================


class AITaskState:
    """AI Task state constants"""

    PENDING = 0  # 待执行
    RUNNING = 1  # 执行中
    SUCCESS = 2  # 成功
    FAILED = 3  # 失败
    CANCELLED = 4  # 取消
    TIMEOUT = 5  # 超时失败

    @classmethod
    def get_description(cls, state: int) -> str:
        """Get state description"""
        descriptions = {
            cls.PENDING: "待执行",
            cls.RUNNING: "执行中",
            cls.SUCCESS: "成功",
            cls.FAILED: "失败",
            cls.CANCELLED: "已取消",
            cls.TIMEOUT: "超时失败",
        }
        return descriptions.get(state, "未知状态")

    @classmethod
    def is_completed(cls, state: Optional[int]) -> bool:
        """Check if task state indicates completion (success, failed, cancelled, or timeout)."""
        return state is not None and state >= cls.SUCCESS


# ==================== Sync Create Task Schemas ====================


class SyncCreateAITaskRequest(BaseModel):
    """Schema for creating AI task synchronously - same as CreateAITaskRequest."""

    model_name: str = Field(default="dify", description="模型名称")
    task_type: str = Field(default="sdp_tryon3", description="任务类型")
    params: Dict[str, Any] = Field(..., description="任务参数")
    biz_type: Optional[str] = Field(None, description="业务类型（可选）")


class SyncCreateAITaskResponseData(BaseModel):
    """Schema for sync create task response data - returns full task details."""

    task_id: str = Field(..., description="任务ID")
    model_name: str = Field(..., description="模型名称")
    task_type: str = Field(..., description="任务类型")
    biz_type: Optional[str] = Field(None, description="业务类型")
    state: int = Field(..., description="任务状态：0待执行，1执行中，2成功，3失败，4取消，5超时失败")
    progress: Optional[float] = Field(None, description="进度")
    input_params: Optional[Dict[str, Any]] = Field(None, description="输入参数")
    output: Optional[Dict[str, Any]] = Field(None, description="输出结果")
    message: Optional[str] = Field(None, description="信息")


class SyncCreateAITaskResponse(BaseModel):
    """Schema for sync create task response."""

    success: bool = Field(..., description="是否成功")
    message: str = Field(default="", description="消息")
    data: Optional[SyncCreateAITaskResponseData] = Field(None, description="任务详情")
    timed_out: bool = Field(default=False, description="是否超时")
