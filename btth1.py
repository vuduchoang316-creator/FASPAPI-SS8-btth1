from fastapi import FastAPI , HTTPException,status , Request
from pydantic import BaseModel,Field
from datetime import datetime 
from fastapi.exceptions import ResponseValidationError
from fastapi.responses import JSONResponse
from typing import Optional, Any 
app = FastAPI()


class CreateCarriers(BaseModel):
    code: str
    name: str = Field(min_length=3)
    max_weight_capacity: int = Field(gt=0)
    status: str

class UpdateCarrier(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = Field(default=None, min_length=3)
    max_weight_capacity: Optional[int] = Field(default=None, gt=0)
    status: Optional[str] = None
class BaseResponse(BaseModel):
    status_code: int
    message: str
    data: Optional[Any] = None 
    errors: Optional[Any] = None
    time_stamp: str
    path: str

class CreateShipments(BaseModel):    
    carrier_id: int 
    order_reference: str
    total_weight: int = Field(gt=0)
    dispatch_date: str
    shift: str 

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]
status_carry = ['ACTIVE', 'INACTIVE', 'SUSPENDED']
shift = ['MORNING', 'AFTERNOON', 'NIGHT']
def create_response( request:Request , status_code:int , message:str, data = None , errors = None):
    return BaseResponse(
        status_code= status_code,
        message= message,
        data= data,
        errors= errors,
        time_stamp= datetime.now().isoformat(),
        path= request.url.path
    )

@app.exception_handler(HTTPException)
def http_exception_handler(request:Request,exc:HTTPException):
    response = create_response(
        request,
        exc.status_code,
        "Failed",
        errors = exc.detail
    )
    return JSONResponse(
        status_code=exc.status_code,
        content= response.model_dump()
    )

@app.exception_handler(Exception)
def global_exception_handler(request:Request,exc:Exception):
    response = create_response(
        request,
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "Hệ thống đang trục trặc",
        errors = str(exc)
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=response.model_dump()
    )

@app.exception_handler(ResponseValidationError)
def validation_errors(request:Request,exc:ResponseValidationError):
    response = create_response(
        request,
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "Validation Errors",
        errors = exc.errors()
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=response.model_dump()
    )

@app.get('/carriers')
def get_carriers(request:Request,
                keyword:Optional[str] = None,
                statusc:Optional[str] = None,
                min_weight:Optional[int] = None):
    result = carriers
    if keyword:
        if not keyword.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="keyword không hợp lệ"
            )
        result = [carrier for carrier in result if keyword.lower() in carrier['code'].lower() or keyword.lower() in carrier['name']]
    if statusc:
        if statusc.upper() not in status_carry:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Trạng thái không hợp lệ"
            )
        result = [carrier for carrier in result if carrier['status'] == statusc.upper()]
    if min_weight:
        if min_weight < 0: 
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Gia tri bi âm"
            )
        result = [carrier for carrier in result if carrier['max_weight_capacity'] >= min_weight]
    return create_response(
        request,
        status.HTTP_200_OK,
        "Lấy danh sách đối tác thành công",
        result
    )
@app.post('/carriers')
def create_carriers(request:Request,create_carriers:CreateCarriers):
    id = max((carry['id'] for carry in carriers),default=0) + 1
    if any(create_carriers.code == carry['code'] for carry in carriers):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail= "Mã code đã tồn tại"
        )
    if not create_carriers.name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Lỗi tên để trống"
        )
    if  create_carriers.status.upper() not in status_carry:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trạng thái không hợp lệ"
        )
    new_carrier = {
        'id':id,
        **create_carriers.dict()
    }
    carriers.append(new_carrier)
    return create_response(
        request,
        status.HTTP_201_CREATED,
        "Thêm đối tác vận chuyển thành công",
        new_carrier
    )

@app.put('/carriers/{carrier_id}')
def update_carrier(carrier_id:int,request:Request,update_carrier: UpdateCarrier):
    for i , carrier in enumerate(carriers):
        if carrier['id'] == carrier_id:
            carriers[i].update(update_carrier.model_dump(exclude_unset=True))
            return create_response(
                request,
                status.HTTP_200_OK,
                "Cập nhật thành công",
                update_carrier
            )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail='Carrier not found'
    )

@app.delete('/carriers/{carrier_id}')
def delete_carrier(carrier_id:int,request:Request):
    for carrier in carriers:
        if carrier['id'] == carrier_id:
            carriers.remove(carrier)
            return create_response(
                request,
                status.HTTP_200_OK,
                'Xóa thành công',
                carrier
            )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail='Carrier not found'
    )

@app.get('/carriers/{carrier_id}')
def get_detail(carrier_id:int,request:Request):
    carrier = next((carrier for carrier in carriers if carrier['id'] == carrier_id),None)
    if not carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier not found"
        )
    return create_response(
        request,
        status.HTTP_200_OK,
        "Chi tiết đối tác vận chuyển",
        carrier
    )

@app.post('/shipments')
def create_shipment(request:Request,create_shipment:CreateShipments):
    new_carrier = next((carrier for carrier in carriers if create_shipment.carrier_id == carrier['id']),None)
    new_id = max((shipment['id'] for shipment in shipments),default=0) + 1
    if not new_carrier:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carrier_id not found"
        )
    if new_carrier['status']!= "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Đối tác vận chuyển không hoạt động"
        )
    if create_shipment.total_weight > new_carrier['max_weight_capacity']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="total_weight vượt quá năng lực vận chuyển tối đa "
        )
    duplicate = any(
        shipment["dispatch_date"] == create_shipment.dispatch_date
        and shipment["shift"] == create_shipment.shift
        for shipment in shipments
    )
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Shift mang giá chị không đúng"
        )
    if create_shipment.shift.upper() not in shift:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Shift mang giá chị không đúng"
        )
    shipment =   {
    "id": new_id,
    "carrier_id": create_shipment.carrier_id,
    "order_reference": create_shipment.order_reference,
    "total_weight": create_shipment.total_weight,
    "dispatch_date": create_shipment.dispatch_date,
    "shift": create_shipment.shift.upper()
        }
    shipments.append(
        shipment
    )
    return create_response(
        request,
        status.HTTP_201_CREATED,
        "Thêm thành công",
        shipment
    )


