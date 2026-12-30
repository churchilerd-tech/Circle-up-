import grpc

from app.database import SessionLocal

from app.grpc_server.grpc_auth import authenticate_grpc_context
from app.grpc_server.group_client import GroupServiceClient

from app.models.expense import Expense
from app.models.expense_split import ExpenseSplit
from app.models.settlement import Settlement
from app.models.event import Event
from app.models.event_participant import EventParticipant

from proto.collaboration import collaboration_pb2 as pb
from proto.collaboration import collaboration_pb2_grpc as pb_grpc


class CollaborationServicer(
    pb_grpc.CollaborationServiceServicer
):

    # ==========================================
    # AUTHENTICATION AND AUTHORIZATION
    # ==========================================

    def authenticate(self, context):
        """Authenticate JWT and obtain the actual user ID."""
        return authenticate_grpc_context(context)

    def get_user_id(self, user_id, context):
        """Convert string user ID into database integer ID."""
        try:
            value = int(user_id)

            if value <= 0:
                raise ValueError

            return value

        except (ValueError, TypeError):
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Invalid user ID"
            )

    def authorize_group(self, group_id, user_id, context):
        """Check whether the authenticated user belongs to a group."""

        client = None
        response = None

        try:
            client = GroupServiceClient()

            response = client.check_membership(
                group_id=int(group_id),
                user_id=str(user_id)
            )

        except grpc.RpcError:
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "Unable to verify group membership"
            )

        except Exception:
            context.abort(
                grpc.StatusCode.UNAVAILABLE,
                "Unable to verify group membership"
            )

        finally:
            if client:
                try:
                    client.close()
                except Exception:
                    pass

                
        if not response.is_member:
            context.abort(
                grpc.StatusCode.PERMISSION_DENIED,
                "User is not a member of this group"
            )
    # ==========================================
    # DATABASE HELPERS
    # ==========================================

    def get_expense(self, expense_id, db, context):
        expense = db.query(Expense).filter(
            Expense.id == expense_id
        ).first()

        if expense is None:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                "Expense not found"
            )

        return expense

    def get_event(self, event_id, db, context):
        event = db.query(Event).filter(
            Event.id == event_id
        ).first()

        if event is None:
            context.abort(
                grpc.StatusCode.NOT_FOUND,
                "Event not found"
            )

        return event

    # ==========================================
    # PROTOBUF CONVERSION HELPERS
    # ==========================================

    def expense_to_proto(self, expense):
        result = pb.Expense(
            expense_id=expense.id,
            group_id=expense.group_id,
            paid_by=str(expense.paid_by),
            title=expense.title,
            amount=expense.amount,
            description=expense.description or ""
        )

        if expense.created_at:
            result.created_at.FromDatetime(expense.created_at)

        return result

    def split_to_proto(self, split):
        return pb.ExpenseSplit(
            split_id=split.id,
            expense_id=split.expense_id,
            user_id=str(split.user_id),
            amount=split.amount,
            is_paid=split.is_paid
        )

    def settlement_to_proto(self, settlement):
        result = pb.Settlement(
            settlement_id=settlement.id,
            group_id=settlement.group_id,
            from_user=str(settlement.from_user),
            to_user=str(settlement.to_user),
            amount=settlement.amount
        )

        if settlement.created_at:
            result.created_at.FromDatetime(
                settlement.created_at
            )

        return result

    def event_to_proto(self, event):
        result = pb.Event(
            event_id=event.id,
            group_id=event.group_id,
            created_by=str(event.created_by),
            title=event.title,
            description=event.description or "",
            location=event.location or ""
        )

        if event.event_date:
            result.event_date.FromDatetime(event.event_date)

        if event.created_at:
            result.created_at.FromDatetime(event.created_at)

        return result

    def participant_to_proto(self, participant):
        return pb.EventParticipant(
            participant_id=participant.id,
            event_id=participant.event_id,
            user_id=str(participant.user_id),
            status=participant.status
        )

    # ==========================================
    # 1. CREATE EXPENSE
    # ==========================================

    def CreateExpense(self, request, context):

        user_id = self.authenticate(context)

        self.authorize_group(
            request.group_id,
            user_id,
            context
        )

        payer_id = self.get_user_id(
            request.paid_by,
            context
        )

        if request.amount <= 0:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Expense amount must be positive"
            )

        if not request.title or len(request.title) > 100:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Invalid expense title"
            )

        db = SessionLocal()

        try:
            expense = Expense(
                group_id=request.group_id,
                paid_by=payer_id,
                title=request.title,
                amount=request.amount,
                description=request.description or None
            )

            db.add(expense)
            db.commit()
            db.refresh(expense)

            return pb.ExpenseResponse(
                expense=self.expense_to_proto(expense)
            )

        finally:
            db.close()

    # ==========================================
    # 2. GET GROUP EXPENSES
    # ==========================================

    def GetGroupExpenses(self, request, context):

        user_id = self.authenticate(context)

        self.authorize_group(
            request.group_id,
            user_id,
            context
        )

        db = SessionLocal()

        try:
            expenses = db.query(Expense).filter(
                Expense.group_id == request.group_id
            ).all()

            return pb.ExpensesResponse(
                expenses=[
                    self.expense_to_proto(expense)
                    for expense in expenses
                ]
            )

        finally:
            db.close()

    # ==========================================
    # 3. GET EXPENSE
    # ==========================================

    def GetExpense(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            expense = self.get_expense(
                request.expense_id,
                db,
                context
            )

            self.authorize_group(
                expense.group_id,
                user_id,
                context
            )

            return pb.ExpenseResponse(
                expense=self.expense_to_proto(expense)
            )

        finally:
            db.close()

    # ==========================================
    # 4. UPDATE EXPENSE
    # ==========================================

    def UpdateExpense(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            expense = self.get_expense(
                request.expense_id,
                db,
                context
            )

            self.authorize_group(
                expense.group_id,
                user_id,
                context
            )

            if request.HasField("title"):
                if not request.title or len(request.title) > 100:
                    context.abort(
                        grpc.StatusCode.INVALID_ARGUMENT,
                        "Invalid expense title"
                    )

                expense.title = request.title

            if request.HasField("amount"):
                if request.amount <= 0:
                    context.abort(
                        grpc.StatusCode.INVALID_ARGUMENT,
                        "Expense amount must be positive"
                    )

                expense.amount = request.amount

            if request.HasField("description"):
                expense.description = request.description or None

            db.commit()
            db.refresh(expense)

            return pb.ExpenseResponse(
                expense=self.expense_to_proto(expense)
            )

        finally:
            db.close()

    # ==========================================
    # 5. DELETE EXPENSE
    # ==========================================

    def DeleteExpense(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            expense = self.get_expense(
                request.expense_id,
                db,
                context
            )

            self.authorize_group(
                expense.group_id,
                user_id,
                context
            )

            db.delete(expense)
            db.commit()

            return pb.OperationResponse(
                success=True,
                message="Expense deleted successfully"
            )

        finally:
            db.close()

    # ==========================================
    # 6. CREATE EXPENSE SPLITS
    # ==========================================

    def CreateExpenseSplits(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            expense = self.get_expense(
                request.expense_id,
                db,
                context
            )

            self.authorize_group(
                expense.group_id,
                user_id,
                context
            )

            if not request.splits:
                context.abort(
                    grpc.StatusCode.INVALID_ARGUMENT,
                    "At least one split is required"
                )

            total_split = sum(
                split.amount for split in request.splits
            )

            if round(total_split, 2) != round(expense.amount, 2):
                context.abort(
                    grpc.StatusCode.INVALID_ARGUMENT,
                    "Total splits must equal expense amount"
                )

            new_splits = []

            for split in request.splits:

                split_user_id = self.get_user_id(
                    split.user_id,
                    context
                )

                if split.amount <= 0:
                    context.abort(
                        grpc.StatusCode.INVALID_ARGUMENT,
                        "Split amount must be positive"
                    )

                new_split = ExpenseSplit(
                    expense_id=expense.id,
                    user_id=split_user_id,
                    amount=split.amount
                )

                db.add(new_split)
                new_splits.append(new_split)

            db.commit()

            for split in new_splits:
                db.refresh(split)

            return pb.SplitsResponse(
                splits=[
                    self.split_to_proto(split)
                    for split in new_splits
                ]
            )

        finally:
            db.close()

    # ==========================================
    # 7. GET EXPENSE SPLITS
    # ==========================================

    def GetExpenseSplits(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            expense = self.get_expense(
                request.expense_id,
                db,
                context
            )

            self.authorize_group(
                expense.group_id,
                user_id,
                context
            )

            splits = db.query(ExpenseSplit).filter(
                ExpenseSplit.expense_id == expense.id
            ).all()

            return pb.SplitsResponse(
                splits=[
                    self.split_to_proto(split)
                    for split in splits
                ]
            )

        finally:
            db.close()

    # ==========================================
    # 8. MARK SPLIT AS PAID
    # ==========================================

    def MarkSplitPaid(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            expense = self.get_expense(
                request.expense_id,
                db,
                context
            )

            self.authorize_group(
                expense.group_id,
                user_id,
                context
            )

            split = db.query(ExpenseSplit).filter(
                ExpenseSplit.id == request.split_id,
                ExpenseSplit.expense_id == request.expense_id
            ).first()

            if split is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Expense split not found"
                )

            split.is_paid = True

            db.commit()

            return pb.OperationResponse(
                success=True,
                message="Payment marked as paid successfully"
            )

        finally:
            db.close()

    # ==========================================
    # 9. GET GROUP BALANCES
    # ==========================================

    def GetGroupBalances(self, request, context):

        user_id = self.authenticate(context)

        self.authorize_group(
            request.group_id,
            user_id,
            context
        )

        db = SessionLocal()

        try:
            expenses = db.query(Expense).filter(
                Expense.group_id == request.group_id
            ).all()

            expense_ids = [
                expense.id for expense in expenses
            ]

            if not expense_ids:
                return pb.BalancesResponse()

            splits = db.query(ExpenseSplit).filter(
                ExpenseSplit.expense_id.in_(expense_ids)
            ).all()

            balances = {}

            for expense in expenses:

                expense_splits = [
                    split for split in splits
                    if split.expense_id == expense.id
                ]

                if not expense_splits:
                    continue

                payer_id = expense.paid_by

                if payer_id not in balances:
                    balances[payer_id] = {
                        "total_paid": 0,
                        "total_owed": 0
                    }

                balances[payer_id]["total_paid"] += expense.amount

            for split in splits:

                split_user_id = split.user_id

                if split_user_id not in balances:
                    balances[split_user_id] = {
                        "total_paid": 0,
                        "total_owed": 0
                    }

                balances[split_user_id]["total_owed"] += split.amount

            result = []

            for uid, values in balances.items():

                total_paid = values["total_paid"]
                total_owed = values["total_owed"]

                result.append(
                    pb.UserBalance(
                        user_id=str(uid),
                        total_paid=total_paid,
                        total_owed=total_owed,
                        net_balance=total_paid - total_owed
                    )
                )

            return pb.BalancesResponse(
                balances=result
            )

        finally:
            db.close()

    # ==========================================
    # 10. CREATE SETTLEMENT
    # ==========================================

    def CreateSettlement(self, request, context):

        user_id = self.authenticate(context)

        self.authorize_group(
            request.group_id,
            user_id,
            context
        )

        from_user = self.get_user_id(
            request.from_user,
            context
        )

        to_user = self.get_user_id(
            request.to_user,
            context
        )

        if request.amount <= 0:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Settlement amount must be positive"
            )

        if from_user == to_user:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Sender and receiver cannot be the same user"
            )

        db = SessionLocal()

        try:
            settlement = Settlement(
                group_id=request.group_id,
                from_user=from_user,
                to_user=to_user,
                amount=request.amount
            )

            db.add(settlement)
            db.commit()
            db.refresh(settlement)

            return pb.SettlementResponse(
                settlement=self.settlement_to_proto(settlement)
            )

        finally:
            db.close()

    # ==========================================
    # 11. GET GROUP SETTLEMENTS
    # ==========================================

    def GetGroupSettlements(self, request, context):

        user_id = self.authenticate(context)

        self.authorize_group(
            request.group_id,
            user_id,
            context
        )

        db = SessionLocal()

        try:
            settlements = db.query(Settlement).filter(
                Settlement.group_id == request.group_id
            ).all()

            return pb.SettlementsResponse(
                settlements=[
                    self.settlement_to_proto(item)
                    for item in settlements
                ]
            )

        finally:
            db.close()

    # ==========================================
    # 12. CREATE EVENT
    # ==========================================

    def CreateEvent(self, request, context):

        user_id = self.authenticate(context)

        self.authorize_group(
            request.group_id,
            user_id,
            context
        )

        if not request.title or len(request.title) > 150:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Invalid event title"
            )

        db = SessionLocal()

        try:
            event = Event(
                group_id=request.group_id,
                created_by=self.get_user_id(user_id, context),
                title=request.title,
                description=request.description or None,
                location=request.location or None,
                event_date=request.event_date.ToDatetime(
                    tzinfo=__import__("datetime").timezone.utc
                )
            )

            db.add(event)
            db.commit()
            db.refresh(event)

            return pb.EventResponse(
                event=self.event_to_proto(event)
            )

        finally:
            db.close()

    # ==========================================
    # 13. GET GROUP EVENTS
    # ==========================================

    def GetGroupEvents(self, request, context):

        user_id = self.authenticate(context)

        self.authorize_group(
            request.group_id,
            user_id,
            context
        )

        db = SessionLocal()

        try:
            events = db.query(Event).filter(
                Event.group_id == request.group_id
            ).all()

            return pb.EventsResponse(
                events=[
                    self.event_to_proto(event)
                    for event in events
                ]
            )

        finally:
            db.close()

    # ==========================================
    # 14. GET EVENT
    # ==========================================

    def GetEvent(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            event = self.get_event(
                request.event_id,
                db,
                context
            )

            self.authorize_group(
                event.group_id,
                user_id,
                context
            )

            return pb.EventResponse(
                event=self.event_to_proto(event)
            )

        finally:
            db.close()

    # ==========================================
    # 15. UPDATE EVENT
    # ==========================================

    def UpdateEvent(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            event = self.get_event(
                request.event_id,
                db,
                context
            )

            self.authorize_group(
                event.group_id,
                user_id,
                context
            )

            if request.HasField("title"):
                if not request.title or len(request.title) > 150:
                    context.abort(
                        grpc.StatusCode.INVALID_ARGUMENT,
                        "Invalid event title"
                    )

                event.title = request.title

            if request.HasField("description"):
                event.description = request.description or None

            if request.HasField("location"):
                event.location = request.location or None

            if request.HasField("event_date"):
                event.event_date = request.event_date.ToDatetime(
                    tzinfo=__import__("datetime").timezone.utc
                )

            db.commit()
            db.refresh(event)

            return pb.EventResponse(
                event=self.event_to_proto(event)
            )

        finally:
            db.close()

    # ==========================================
    # 16. DELETE EVENT
    # ==========================================

    def DeleteEvent(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            event = self.get_event(
                request.event_id,
                db,
                context
            )

            self.authorize_group(
                event.group_id,
                user_id,
                context
            )

            db.delete(event)
            db.commit()

            return pb.OperationResponse(
                success=True,
                message="Event deleted successfully"
            )

        finally:
            db.close()

    # ==========================================
    # 17. JOIN EVENT
    # ==========================================

    def JoinEvent(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            event = self.get_event(
                request.event_id,
                db,
                context
            )

            self.authorize_group(
                event.group_id,
                user_id,
                context
            )

            actual_user_id = self.get_user_id(
                user_id,
                context
            )

            existing = db.query(EventParticipant).filter(
                EventParticipant.event_id == request.event_id,
                EventParticipant.user_id == actual_user_id
            ).first()

            if existing:
                context.abort(
                    grpc.StatusCode.ALREADY_EXISTS,
                    "User already joined this event"
                )

            participant = EventParticipant(
                event_id=request.event_id,
                user_id=actual_user_id
            )

            db.add(participant)
            db.commit()

            return pb.OperationResponse(
                success=True,
                message="Joined event successfully"
            )

        finally:
            db.close()

    # ==========================================
    # 18. CANCEL EVENT PARTICIPATION
    # ==========================================

    def CancelEventParticipation(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            event = self.get_event(
                request.event_id,
                db,
                context
            )

            self.authorize_group(
                event.group_id,
                user_id,
                context
            )

            actual_user_id = self.get_user_id(
                user_id,
                context
            )

            participant = db.query(EventParticipant).filter(
                EventParticipant.event_id == request.event_id,
                EventParticipant.user_id == actual_user_id
            ).first()

            if participant is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Participation not found"
                )

            db.delete(participant)
            db.commit()

            return pb.OperationResponse(
                success=True,
                message="Participation cancelled successfully"
            )

        finally:
            db.close()

    # ==========================================
    # 19. GET EVENT PARTICIPANTS
    # ==========================================

    def GetEventParticipants(self, request, context):

        user_id = self.authenticate(context)

        db = SessionLocal()

        try:
            event = self.get_event(
                request.event_id,
                db,
                context
            )

            self.authorize_group(
                event.group_id,
                user_id,
                context
            )

            participants = db.query(EventParticipant).filter(
                EventParticipant.event_id == request.event_id
            ).all()

            return pb.ParticipantsResponse(
                participants=[
                    self.participant_to_proto(participant)
                    for participant in participants
                ]
            )

        finally:
            db.close()

    # ==========================================
    # 20. UPDATE EVENT RSVP
    # ==========================================

    def UpdateEventRSVP(self, request, context):

        user_id = self.authenticate(context)

        allowed_statuses = [
            "going",
            "maybe",
            "not_going"
        ]

        if request.status not in allowed_statuses:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Invalid RSVP status"
            )

        db = SessionLocal()

        try:
            event = self.get_event(
                request.event_id,
                db,
                context
            )

            self.authorize_group(
                event.group_id,
                user_id,
                context
            )

            actual_user_id = self.get_user_id(
                user_id,
                context
            )

            participant = db.query(EventParticipant).filter(
                EventParticipant.event_id == request.event_id,
                EventParticipant.user_id == actual_user_id
            ).first()

            if participant is None:
                context.abort(
                    grpc.StatusCode.NOT_FOUND,
                    "Participation not found"
                )

            participant.status = request.status

            db.commit()

            return pb.OperationResponse(
                success=True,
                message="RSVP status updated successfully"
            )

        finally:
            db.close()