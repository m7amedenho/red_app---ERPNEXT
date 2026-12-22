def after_migrate():
    from red_app.delivery_v3 import after_migrate as delivery_after_migrate
    from red_app.document_controls import install as install_document_controls
    from red_app.exchange_rates import install as install_exchange_rates
    from red_app.purchase_item_discounts import install as install_purchase_item_discounts
    from red_app.translation_fixes import after_migrate as translations_after_migrate

    delivery_after_migrate()
    translations_after_migrate()
    document_controls_result = install_document_controls()
    install_exchange_rates()
    install_purchase_item_discounts()
    from red_app.accounting_workspace import install as install_accounting_workspace

    workspace_result = install_accounting_workspace()
    return {
        "document_controls": document_controls_result,
        "exchange_rates": "installed",
        "purchase_item_discounts": "installed",
        "accounting_workspace": workspace_result,
    }
