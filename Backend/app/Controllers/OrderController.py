# app/Controllers/OrderController.py
# What a buyer may do with their own orders. Staff: app/Controllers/admin/AdminOrderController.py.
from typing import Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.Models import User
from app.Schemas.order import OrderFulfillmentDetailInput, OrderFulfillmentDetailResponse, OrderResponse
from app.Services.OrderService import OrderService
from app.Utils.Logger import logger


class OrderController:
    @staticmethod
    def get_by_id(id: int, current_user: User, db: Session) -> OrderResponse:
        try:
            return OrderService.get_by_id(id, current_user, db)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in get_by_id: {e}")
            raise

    @staticmethod
    def list_mine(current_user: User, cursor: Optional[int], limit: int, db: Session) -> list[OrderResponse]:
        try:
            return OrderService.list_mine(current_user, cursor, limit, db)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in list_mine: {e}")
            raise

    @staticmethod
    def submit_fulfillment_details(
        order_id: int, data: OrderFulfillmentDetailInput, current_user: User, db: Session,
    ) -> OrderFulfillmentDetailResponse:
        try:
            return OrderService.submit_fulfillment_details(order_id, data, current_user, db)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error in submit_fulfillment_details: {e}")
            raise
