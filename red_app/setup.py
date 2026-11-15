def after_migrate():
    from red_app.customer_workflow import after_migrate as customer_workflow_after_migrate
    from red_app.party_adjustment_notices import install as install_party_adjustment_notices

    customer_workflow_result = customer_workflow_after_migrate()
    notices_result = install_party_adjustment_notices()
    return {"customer_workflow": customer_workflow_result, "party_adjustment_notices": notices_result}
