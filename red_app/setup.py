def after_migrate():
    from red_app.customer_workflow import after_migrate as customer_workflow_after_migrate
    from red_app.party_adjustment_notices import install as install_party_adjustment_notices

    customer_workflow_result = customer_workflow_after_migrate()
    notices_result = install_party_adjustment_notices()
    from red_app.accounting_workspace import install as install_accounting_workspace

    workspace_result = install_accounting_workspace()
    return {"customer_workflow": customer_workflow_result, "party_adjustment_notices": notices_result, "accounting_workspace": workspace_result}
