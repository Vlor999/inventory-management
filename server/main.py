import uuid
from datetime import date, datetime, timedelta
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Literal, NamedTuple, Optional
from pydantic import BaseModel, Field
from constants import RESTOCKING_ORDER_NUMBER_PREFIX, WAREHOUSE_LEAD_TIME_DAYS
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

def filter_orders(*, warehouse: Optional[str], category: Optional[str],
                  status: Optional[str], month: Optional[str]) -> list:
    """Orders matching the warehouse, category, status and month/quarter filters"""
    return filter_by_month(apply_filters(orders, warehouse, category, status), month)

def find_or_404(records: list, *, field: str, value: str, not_found: str) -> dict:
    """Return the first record whose `field` equals `value`, or raise a 404 with the `not_found` detail."""
    record = next((r for r in records if r.get(field) == value), None)
    if record is None:
        raise HTTPException(status_code=404, detail=not_found)
    return record

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    current_stock: Optional[int] = None
    unit_cost: Optional[float] = None

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    unit_cost: float = Field(gt=0)
    expected_delivery_date: date
    notes: Optional[str] = None

# Field names are camelCase to match the task objects the client already uses (TasksModal, useAuth)
class Task(BaseModel):
    id: str
    title: str
    priority: Literal["high", "medium", "low"]
    dueDate: date
    status: Literal["pending", "completed"]

class CreateTaskRequest(BaseModel):
    title: str = Field(min_length=1)
    priority: Literal["high", "medium", "low"] = "medium"
    dueDate: date

class RestockingOrderItemRequest(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

class CreateRestockingOrderRequest(BaseModel):
    warehouse: str
    budget: float = Field(ge=0)
    items: List[RestockingOrderItemRequest] = Field(min_length=1)

class RestockingOrderItem(BaseModel):
    sku: str
    name: str
    quantity: int
    unit_cost: float
    line_total: float

class RestockingWarehouse(BaseModel):
    name: str
    lead_time_days: int

class RestockingOrder(BaseModel):
    id: str
    order_number: str
    warehouse: str
    budget: float
    items: List[RestockingOrderItem]
    total_cost: float
    submitted_at: str
    lead_time_days: int
    expected_delivery: str

# Submitted restocking orders, kept in memory only (reset on server restart)
restocking_orders: List[dict] = []

# Tasks created from the UI, kept in memory only (reset on server restart)
tasks: List[dict] = []

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    return find_or_404(inventory_items, field="id", value=item_id, not_found="Item not found")

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    return filter_orders(warehouse=warehouse, category=category, status=status, month=month)

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    return find_or_404(orders, field="id", value=order_id, not_found="Order not found")

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.post("/api/purchase-orders", response_model=PurchaseOrder, status_code=201)
def create_purchase_order(request: CreatePurchaseOrderRequest):
    """Create the purchase order of a backlog item (one per item, kept in memory)"""
    if not any(item["id"] == request.backlog_item_id for item in backlog_items):
        raise HTTPException(status_code=404, detail=f"Backlog item {request.backlog_item_id} not found")
    if any(po["backlog_item_id"] == request.backlog_item_id for po in purchase_orders):
        raise HTTPException(
            status_code=409,
            detail=f"Backlog item {request.backlog_item_id} already has a purchase order",
        )
    purchase_order = {
        **request.model_dump(mode="json"),
        "id": str(len(purchase_orders) + 1),
        "status": "Pending",
        "created_date": date.today().isoformat(),
    }
    purchase_orders.append(purchase_order)
    return purchase_order

@app.get("/api/purchase-orders/{backlog_item_id}", response_model=PurchaseOrder)
def get_purchase_order_by_backlog_item(backlog_item_id: str):
    """Get the purchase order of a backlog item"""
    return find_or_404(purchase_orders, field="backlog_item_id", value=backlog_item_id,
                       not_found=f"Purchase order for backlog item {backlog_item_id} not found")

@app.get("/api/tasks", response_model=List[Task])
def get_tasks():
    """Get tasks, most recent first"""
    return list(reversed(tasks))

@app.post("/api/tasks", response_model=Task, status_code=201)
def create_task(request: CreateTaskRequest):
    """Create a pending task"""
    task = {**request.model_dump(), "id": uuid.uuid4().hex, "status": "pending"}
    tasks.append(task)
    return task

def find_task(task_id: str) -> dict:
    """Return the stored task with this id, or raise a 404"""
    return find_or_404(tasks, field="id", value=task_id, not_found=f"Task {task_id} not found")

@app.delete("/api/tasks/{task_id}", status_code=204)
def delete_task(task_id: str):
    """Delete a task"""
    tasks.remove(find_task(task_id))
    return Response(status_code=204)

@app.patch("/api/tasks/{task_id}", response_model=Task)
def toggle_task(task_id: str):
    """Toggle a task between pending and completed"""
    task = find_task(task_id)
    task["status"] = "completed" if task["status"] == "pending" else "pending"
    return task

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = filter_orders(warehouse=warehouse, category=category, status=status, month=month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

@app.get("/api/reports/quarterly")
def get_quarterly_reports(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get quarterly performance reports with the same optional filters as /api/orders"""
    filtered_orders = filter_orders(warehouse=warehouse, category=category, status=status, month=month)

    # Calculate quarterly statistics from orders
    quarters = {}

    for order in filtered_orders:
        order_date = order.get('order_date', '')
        quarter = next((q for q, months in QUARTER_MAP.items() if any(m in order_date for m in months)), None)
        if quarter is None:
            continue

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    result = []
    for q, data in quarters.items():
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    # Sort by quarter
    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get month-over-month trends with the same optional filters as /api/orders"""
    filtered_orders = filter_orders(warehouse=warehouse, category=category, status=status, month=month)

    months = {}

    for order in filtered_orders:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        order_month = order_date[:7]  # Gets YYYY-MM

        if order_month not in months:
            months[order_month] = {
                'month': order_month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[order_month]['order_count'] += 1
        months[order_month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[order_month]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

@app.get("/api/restocking/warehouses", response_model=List[RestockingWarehouse])
def get_restocking_warehouses():
    """Destination warehouses of a restocking order with their delivery lead time"""
    return [{"name": name, "lead_time_days": days} for name, days in WAREHOUSE_LEAD_TIME_DAYS.items()]

class RestockingPricingError(Exception):
    """A restocking item the server cannot price; the message names the SKU and the cause."""

class PricedItem(NamedTuple):
    """The name and unit cost the server sets on a restocking order line (ADR 0005 precedence)."""
    name: str
    unit_cost: float

def price_restocking_item(sku: str, *, inventory: list, forecasts: list) -> PricedItem:
    """Return the name and unit cost the server uses for a SKU, per ADR 0005.

    Receives the inventory records and the demand forecast records to look the SKU up in.

    The unit cost comes from inventory when the SKU is there, otherwise from the
    demand forecast; the name comes from the forecast when there is one, otherwise
    from inventory. Raises RestockingPricingError for an unknown SKU, a SKU with no
    unit cost, or a SKU whose unit cost is not positive.
    """
    inventory_item = next((i for i in inventory if i["sku"] == sku), None)
    forecast = next((f for f in forecasts if f["item_sku"] == sku), None)
    if inventory_item is None and forecast is None:
        raise RestockingPricingError(f"Unknown SKU: {sku}")
    name = forecast["item_name"] if forecast else inventory_item["name"]
    unit_cost = inventory_item["unit_cost"] if inventory_item else forecast.get("unit_cost")
    if unit_cost is None:
        raise RestockingPricingError(f"SKU {sku} has no unit cost")
    if unit_cost <= 0:
        raise RestockingPricingError(f"SKU {sku} has a unit cost that is not positive")
    return PricedItem(name, unit_cost)

@app.get("/api/restocking/orders", response_model=List[RestockingOrder])
def get_restocking_orders():
    """Get submitted restocking orders, most recent first"""
    return list(reversed(restocking_orders))

@app.post("/api/restocking/orders", response_model=RestockingOrder, status_code=201)
def create_restocking_order(request: CreateRestockingOrderRequest):
    """Submit a restocking order; totals and delivery date are computed server-side"""
    lead_time_days = WAREHOUSE_LEAD_TIME_DAYS.get(request.warehouse)
    if lead_time_days is None:
        raise HTTPException(status_code=400, detail=f"Unknown warehouse: {request.warehouse}")

    items = []
    for item in request.items:
        try:
            priced = price_restocking_item(item.sku, inventory=inventory_items, forecasts=demand_forecasts)
        except RestockingPricingError as error:
            raise HTTPException(status_code=400, detail=str(error))
        items.append({
            "sku": item.sku,
            "name": priced.name,
            "quantity": item.quantity,
            "unit_cost": priced.unit_cost,
            "line_total": round(item.quantity * priced.unit_cost, 2),
        })
    total_cost = round(sum(item["line_total"] for item in items), 2)
    if total_cost > request.budget:
        raise HTTPException(
            status_code=400,
            detail=f"Order total {total_cost:.2f} exceeds budget {request.budget:.2f}",
        )

    submitted_at = datetime.now().replace(microsecond=0)
    sequence = len(restocking_orders) + 1
    order = {
        "id": str(sequence),
        "order_number": f"{RESTOCKING_ORDER_NUMBER_PREFIX}{submitted_at.year}-{sequence:04d}",
        "warehouse": request.warehouse,
        "budget": request.budget,
        "items": items,
        "total_cost": total_cost,
        "submitted_at": submitted_at.isoformat(),
        "lead_time_days": lead_time_days,
        "expected_delivery": (submitted_at + timedelta(days=lead_time_days)).isoformat(),
    }
    restocking_orders.append(order)
    return order

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
