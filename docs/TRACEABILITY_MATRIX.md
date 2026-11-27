# HotelTech Assist — Requirements-to-Test Traceability Matrix

This document maps the functional and security requirements of the current HotelTech Assist prototype to the application components and automated tests that verify them. It also identifies areas that should receive additional manual or automated verification before a deployment decision.

> **Prototype scope:** HotelTech Assist is a pre-deployment web application prototype. Use synthetic or otherwise authorised test data. The current implementation is not connected to live hotel systems and this matrix is not a production-readiness certification.

## 1. Purpose and how to read this matrix

Each requirement has a stable identifier (`REQ-xx`) for cross-referencing within the project documentation. Test references use the repository path and exact pytest function name, for example:

```text
support/tests.py::test_staff_can_submit_request
```

The coverage descriptions indicate the extent of direct automated test evidence:

| Coverage | Meaning |
|---|---|
| **Covered** | One or more automated tests directly verify the stated behaviour. |
| **Partially covered** | Automated tests verify part of the behaviour, but not every role, variant or expected outcome. |
| **Manual check recommended** | The behaviour is implemented, but automated tests do not establish the complete user-facing or deployment outcome. |
| **Not implemented / out of scope** | The capability is not part of the current prototype. |

A test reference indicates that a test exists; it does not, by itself, assert that the test passed in the latest execution. Record test-run results separately for each release candidate.

## 2. Functional requirements and test coverage

| ID | Requirement / expected behaviour | Main implementation areas | Automated test references | Coverage |
|---|---|---|---|---|
| **REQ-01** | Authenticated users can sign in and sign out. Invalid credentials are handled without revealing whether a username exists. | `accounts/views.py`, `accounts/forms.py`, `config/urls.py` | `accounts/test_security.py::test_anonymous_user_can_access_login_page`; `accounts/test_security.py::test_authenticated_user_visiting_login_is_redirected`; `accounts/test_security_management.py::test_login_errors_are_generic` | **Covered** for the tested authentication and generic-error paths. The full sign-in/sign-out journey should also be checked in the browser. |
| **REQ-02** | Access is restricted according to the user's organisational role and the record relationship relevant to that role. | `accounts/permissions.py`, `support/views.py`, `inventory/views.py` | `accounts/tests.py::test_user_has_correct_role`; `accounts/tests.py::test_user_cannot_claim_another_role`; `accounts/tests.py::test_user_without_role_is_denied`; `accounts/tests.py::test_manager_can_access_restricted_view`; `accounts/tests.py::test_staff_cannot_access_manager_view`; `support/tests.py::test_staff_cannot_view_another_users_request`; `support/tests.py::test_technician_cannot_view_other_assignment`; `support/test_dashboard.py::test_staff_and_technicians_are_denied_dashboard_access` | **Covered** for the role and record-access cases represented by these tests. |
| **REQ-03** | All four organisational roles can submit a support request. The signed-in user is recorded as reporter, and the request is initially unassigned with an initial activity record. | `support/views.py`, `support/forms.py`, `support/models.py` | `support/tests.py::test_staff_can_submit_request`; `support/test_display_formatting.py::test_create_request_embeds_assets_grouped_by_location` | **Partially covered.** The core submission path is tested using a Staff account; the equivalent submission path for all other roles is not independently asserted in the cited test. |
| **REQ-04** | A request may optionally reference an asset. If an asset is selected, it must be active and belong to the selected location. | `support/forms.py`, `inventory/models.py` | `support/tests.py::test_mismatched_asset_location_is_rejected`; `support/test_display_formatting.py::test_create_request_rejects_inactive_asset_submitted_directly` | **Covered** for asset/location consistency and rejection of an inactive asset submitted directly. |
| **REQ-05** | Users see only the support requests permitted by their role: Staff see requests they reported, Technicians see requests assigned to them, and Managers / Administrators can see all requests. | `support/views.py` (`visible_requests`) | `support/tests.py::test_staff_can_view_own_request`; `support/tests.py::test_staff_cannot_view_another_users_request`; `support/tests.py::test_technician_can_view_assigned_request`; `support/tests.py::test_technician_cannot_view_other_assignment` | **Covered** for the principal request-visibility boundaries. |
| **REQ-06** | Managers and Administrators can assign an active Technician to a request or remove an existing assignment. Assignment changes are recorded in request activity. | `support/views.py`, `support/forms.py` | `support/tests.py::test_manager_can_assign_technician` | **Partially covered.** The Manager assignment path is directly tested. Administrator assignment and unassignment should be verified separately. |
| **REQ-07** | Assigned Technicians and Managers / Administrators can update request status within the transitions allowed for their role and the request's current status. Closed requests remain terminal. | `support/views.py` (`permitted_status_transitions`, `update_request_status`), `support/forms.py` | `support/tests.py::test_technician_can_update_assigned_request`; `support/tests.py::test_technician_cannot_submit_closed_status`; `support/tests.py::test_empty_status_notes_are_rejected`; `support/tests.py::test_manager_can_close_resolved_request`; `support/tests.py::test_closed_request_is_terminal` | **Partially covered.** Representative Technician and Manager transitions are tested. The full transition table is not independently covered for every role and starting status. |
| **REQ-08** | Assigned Technicians and Managers / Administrators can update request priority. A reason is required, closed requests cannot be reprioritised, and changes are recorded in activity history. | `support/views.py` (`update_request_priority`), `support/forms.py` | `support/tests.py::test_manager_can_update_request_priority`; `support/tests.py::test_administrator_can_update_request_priority`; `support/tests.py::test_assigned_technician_can_update_request_priority`; `support/tests.py::test_technician_cannot_update_another_technicians_priority`; `support/tests.py::test_technician_cannot_update_unassigned_request_priority`; `support/tests.py::test_staff_cannot_update_request_priority`; `support/tests.py::test_closed_request_priority_cannot_be_changed`; `support/tests.py::test_invalid_priority_value_is_rejected`; `support/tests.py::test_empty_priority_update_reason_is_rejected`; `support/tests.py::test_unchanged_priority_does_not_create_activity` | **Covered** for the tested role permissions, validation and activity-generation behaviour. |
| **REQ-09** | Assigned Technicians and Managers / Administrators can add activity notes to permitted requests. Activity history is available on request details. | `support/views.py` (`add_activity`, `request_detail`), `support/forms.py`, `support/models.py` | `support/test_display_formatting.py::test_request_detail_renders_all_activities_as_formatted_bullets`; `support/test_display_formatting.py::test_management_dashboard_formats_recent_activity_details` | **Partially covered.** Activity rendering is tested, but a dedicated test for submitting a free-text `NOTE` through the activity form was not identified. |
| **REQ-10** | All four organisational roles can browse and search the asset register and view asset details. Lists support sorting and pagination. | `inventory/views.py`, `inventory/urls.py` | `inventory/tests.py::test_all_roles_can_view_asset_register`; `inventory/tests.py::test_search_by_asset_tag`; `inventory/tests.py::test_search_by_category`; `inventory/tests.py::test_search_by_location`; `inventory/tests.py::test_asset_register_paginates_twenty_results_and_retains_search`; `inventory/tests.py::test_asset_register_can_sort_asset_tags_both_directions`; `inventory/tests.py::test_all_roles_can_view_asset_details` | **Covered** for the listed browsing, search, sorting and pagination behaviours. |
| **REQ-11** | Managers and Administrators can register and edit assets. Asset tags are normalised and duplicate tags are rejected. Staff and Technicians cannot manage asset records. | `inventory/views.py`, `inventory/forms.py` | `inventory/tests.py::test_manager_and_admin_can_register_assets`; `inventory/tests.py::test_asset_tags_are_normalised_to_uppercase`; `inventory/tests.py::test_duplicate_asset_tags_are_rejected`; `inventory/tests.py::test_manager_and_admin_can_update_existing_assets`; `inventory/tests.py::test_staff_and_technicians_cannot_open_registration_form`; `inventory/tests.py::test_staff_and_technicians_cannot_submit_registration`; `inventory/tests.py::test_staff_and_technicians_cannot_edit_assets`; `inventory/tests.py::test_duplicate_asset_tags_are_rejected_during_editing` | **Covered** for the tested registration, editing, validation and role restrictions. |
| **REQ-12** | Asset-related support history is filtered by role: Staff see their reported requests, Technicians see their assigned requests, and Managers / Administrators see all related requests. | `inventory/views.py` (`asset_detail`) | `inventory/tests.py::test_staff_only_sees_own_asset_support_requests`; `inventory/tests.py::test_technician_only_sees_assigned_asset_support_requests`; `inventory/tests.py::test_manager_and_admin_see_all_asset_support_requests` | **Covered** for the tested history-visibility rules. |
| **REQ-13** | Managers and Administrators can view operational dashboard metrics, recent request/activity information and repeated-incident summaries. | `support/views.py` (`management_dashboard`) | `support/test_dashboard.py::test_manager_and_admin_can_view_dashboard_and_metrics`; `support/test_dashboard.py::test_repeated_asset_incidents_are_aggregated_correctly`; `support/test_dashboard.py::test_repeated_asset_incidents_are_paginated`; `support/test_dashboard.py::test_dashboard_tables_can_be_sorted_independently`; `support/test_dashboard.py::test_staff_and_technicians_are_denied_dashboard_access` | **Covered** for the tested dashboard access, metric aggregation, repeated-incident view, sorting and pagination. Repeated incidents are historical counts, not predictive analysis. |
| **REQ-14** | Managers and Administrators can review account-security events and unlock accounts within their respective authority. An unlock requires a reason and is audited. | `accounts/views.py`, `accounts/security_forms.py`, `accounts/models.py` | `accounts/test_security_management.py::test_manager_and_admin_can_view_security_dashboard`; `accounts/test_security_management.py::test_staff_and_technicians_cannot_view_security_dashboard`; `accounts/test_security_management.py::test_manager_can_unlock_staff_and_technician_accounts`; `accounts/test_security_management.py::test_manager_cannot_unlock_manager_or_admin_accounts`; `accounts/test_security_management.py::test_admin_can_unlock_manager_and_admin_accounts`; `accounts/test_security_management.py::test_unlock_requires_a_valid_reason`; `accounts/test_security_management.py::test_security_event_filters` | **Covered** for the tested dashboard access, unlock permissions, reason validation and filtering. |

## 3. Security and operational requirements

| ID | Requirement / expected behaviour | Main implementation areas | Automated test references | Coverage |
|---|---|---|---|---|
| **SEC-01** | Repeated failed login attempts trigger account lockout within the configured rolling time window; successful login resets the failure counter. | `accounts/forms.py`, `accounts/security.py`, `accounts/models.py` | `accounts/test_security.py::test_failed_login_increments_attempt_counter`; `accounts/test_security.py::test_account_locks_after_five_failed_attempts`; `accounts/test_security.py::test_locked_account_rejects_correct_password`; `accounts/test_security.py::test_successful_login_resets_failed_attempts`; `accounts/test_security.py::test_failed_attempts_expire_outside_rolling_window`; `accounts/test_security.py::test_locked_account_existing_session_is_terminated` | **Covered** for the tested account-lockout scenarios. |
| **SEC-02** | Login requests are rate-limited per source IP. Forwarded client-IP headers are trusted only when received through configured trusted proxies. | `accounts/forms.py`, `accounts/client_ip.py`, `accounts/security.py`, `accounts/models.py` | `accounts/test_security.py::test_login_requests_are_throttled_after_limit`; `accounts/test_security.py::test_ip_throttle_expires_after_rolling_window`; `accounts/test_security.py::test_rate_limit_is_independent_for_each_source_ip`; `accounts/test_client_ip.py::test_direct_connection_uses_remote_addr`; `accounts/test_client_ip.py::test_untrusted_source_cannot_spoof_forwarded_ip`; `accounts/test_client_ip.py::test_trusted_proxy_forwards_client_ip`; `accounts/test_client_ip.py::test_multiple_proxy_chain_identifies_original_client`; `accounts/test_client_ip.py::test_malformed_forwarded_header_uses_remote_addr` | **Covered** for the tested throttling and trusted-proxy cases. |
| **SEC-03** | Session, cookie, CSRF, content-security and browser security settings follow the configured environment. | `config/settings.py`, Django middleware, `support/error_views.py` | `accounts/test_session_security.py::test_session_cookie_security_attributes`; `accounts/test_session_security.py::test_csrf_cookie_uses_samesite_lax`; `accounts/test_session_security.py::test_secure_cookie_flags_when_https_is_enabled`; `accounts/test_session_security.py::test_session_has_thirty_minute_expiry`; `accounts/test_session_security.py::test_login_rotates_existing_session_key`; `accounts/test_http_security_headers.py::test_standard_security_headers_are_present`; `accounts/test_http_security_headers.py::test_enforced_csp_header_is_present`; `accounts/test_http_security_headers.py::test_enforced_csp_policy_contains_required_directives`; `accounts/test_http_security_headers.py::test_login_inline_assets_have_valid_csp_nonces`; `accounts/test_http_security_headers.py::test_csp_nonce_changes_between_responses` | **Covered** for the tested settings and response behaviour. Deployment-specific HTTPS and secure-cookie settings still require environment review. |
| **SEC-04** | HTTPS enforcement and HSTS are applied only when enabled and correctly configured; forwarded HTTPS indicators are accepted only from trusted proxies. | `accounts/middleware.py`, `config/settings.py` | `accounts/test_https.py::test_local_http_login_remains_available`; `accounts/test_https.py::test_http_request_redirects_to_https`; `accounts/test_https.py::test_https_request_is_allowed_and_receives_hsts`; `accounts/test_https.py::test_hsts_header_is_not_sent_over_http`; `accounts/test_https.py::test_trusted_proxy_https_header_is_accepted`; `accounts/test_https.py::test_untrusted_source_cannot_spoof_https_header`; `accounts/test_https.py::test_trusted_proxy_must_send_exact_https_protocol`; `accounts/test_https.py::test_trusted_proxy_http_request_is_redirected` | **Covered** for the tested configuration branches. Actual hosting, TLS certificates and reverse-proxy configuration are outside the local test suite. |
| **SEC-05** | Old login-attempt events, security events and inactive rate-limit state can be removed using the maintenance command, including a safe dry-run mode. | `accounts/management/commands/cleanup_security_data.py` | `accounts/test_security_maintenance.py::test_cleanup_removes_old_login_attempt_events`; `accounts/test_security_maintenance.py::test_cleanup_removes_expired_security_audit_events`; `accounts/test_security_maintenance.py::test_cleanup_removes_inactive_rate_limit_states`; `accounts/test_security_maintenance.py::test_cleanup_dry_run_does_not_delete_records` | **Covered** for the tested cleanup and dry-run behaviour. |
| **OPS-01** | Custom access-denied, not-found, server-error and CSRF-failure pages are displayed without exposing diagnostic tracebacks to end users. | `support/error_views.py`, `config/urls.py`, `config/settings.py` | `support/test_error_pages.py::test_403_uses_custom_access_denied_page`; `support/test_error_pages.py::test_404_uses_custom_page_not_found_page`; `support/test_error_pages.py::test_500_uses_custom_server_error_page`; `support/test_error_pages.py::test_csrf_failure_uses_custom_403_page` | **Covered** for the tested error-page responses. |

## 4. Manual verification checklist

Automated tests verify individual functions and request paths. Before considering a deployment, manually review the complete browser experience and the target hosting configuration.

| ID | Manual check | Expected result |
|---|---|---|
| **MAN-01** | Sign in and sign out using each organisational role. | Each role can authenticate and sees only the navigation and actions intended for it. |
| **MAN-02** | Submit a support request with and without an asset, including an asset at the selected location. | The request is saved with the correct reporter, location, optional asset and initial activity entry. |
| **MAN-03** | Complete a request lifecycle across Staff, Manager and Technician accounts. | The request can be assigned, updated within permitted transitions and reviewed by users with the correct access. |
| **MAN-04** | Add an activity note and inspect the request history. | The note is saved against the correct user and request and is displayed clearly. Confirm that newest-first ordering is acceptable. |
| **MAN-05** | Register and edit an asset; search, sort and paginate the register. | Changes persist and the register controls behave consistently. |
| **MAN-06** | Review the management dashboard and repeated-incident view using synthetic data. | Displayed counts and asset histories agree with the underlying test records. |
| **MAN-07** | Review the security dashboard and perform authorised and unauthorised account-unlock attempts. | The interface reflects the correct authority, requires a reason and records authorised actions. |
| **MAN-08** | Navigate the application using only a keyboard. | Interactive controls can be reached and operated, with visible focus indication and no keyboard trap. |
| **MAN-09** | Review representative pages at desktop and narrow viewport widths. | Content, tables, forms, navigation and error messages remain usable without unintended clipping or horizontal overflow. |
| **MAN-10** | Check labels, validation feedback, headings, colour contrast and screen-reader semantics on key workflows. | The interface communicates controls and errors clearly and has no obvious accessibility blockers. |
| **MAN-11** | Review deployment settings, allowed hosts, secret management, database access, HTTPS, secure cookies, HSTS and trusted proxy configuration. | Settings match the actual hosting environment; development-only settings are not carried into a production deployment. |

Guided manual workflow checks were performed during development. This does not establish that every item in the checklist, or every WCAG 2.2 AA criterion, has been verified for the final release candidate. Repeat the relevant checks before demonstration and record the date, environment, result and supporting evidence. The automated accessibility regression tests and any axe DevTools results should be recorded separately from the manual checklist.

### 4.1 Automated accessibility regression tests

The repository includes a dedicated accessibility regression test module, `support/test_accessibility.py`. These tests provide automated checks for selected colour-token contrast thresholds, navigation semantics and form-validation accessibility attributes.

| Test reference | Verification |
|---|---|
| `support/test_accessibility.py::AccessibilityColourContrastTests::test_muted_text_meets_normal_text_contrast` | Checks that the central muted-text colour token achieves at least 4.5:1 contrast against the defined light interface surfaces. |
| `support/test_accessibility.py::AccessibilityColourContrastTests::test_control_border_meets_non_text_contrast` | Checks that the control-border token achieves at least 3:1 contrast against the defined light interface surfaces. |
| `support/test_accessibility.py::AccessibilityColourContrastTests::test_focus_ring_meets_non_text_contrast` | Checks that the focus-ring token achieves at least 3:1 contrast against the defined light interface surfaces. |
| `support/test_accessibility.py::AccessibilityColourContrastTests::test_brand_yellow_contrasts_with_dark_navigation` | Checks that the brand-yellow navigation accent achieves at least 3:1 contrast against the dark-brown navigation colour. |
| `support/test_accessibility.py::AccessibilityRenderedPageTests::test_support_requests_page_has_skip_link_and_active_navigation` | Checks the Support Requests page for a working skip-link destination and an `aria-current="page"` navigation indicator. |
| `support/test_accessibility.py::AccessibilityRenderedPageTests::test_assets_page_has_skip_link_and_active_navigation` | Checks the Assets page for a working skip-link destination and an `aria-current="page"` navigation indicator. |
| `support/test_accessibility.py::AccessibilityRenderedPageTests::test_security_dashboard_has_skip_link_and_active_navigation` | Checks the Account Security page for a working skip-link destination and an `aria-current="page"` navigation indicator. |
| `support/test_accessibility.py::AccessibilityRenderedPageTests::test_invalid_support_request_fields_have_associated_errors` | Checks that invalid support-request fields expose associated error descriptions and `aria-invalid` attributes. |
| `support/test_accessibility.py::AccessibilityRenderedPageTests::test_invalid_login_fields_have_associated_errors` | Checks that invalid login fields expose associated error descriptions and `aria-invalid` attributes. |
| `support/test_accessibility.py::AccessibilityRenderedPageTests::test_invalid_security_date_filter_has_associated_error` | Checks that an invalid Account Security date filter exposes its associated error and an alert region. |

These tests provide targeted regression coverage; they do not establish complete WCAG 2.2 AA conformance. The colour tests evaluate the defined CSS tokens against selected colour values, while the rendered-page tests inspect specific HTML attributes and relationships. They do not independently verify the complete rendered interface, keyboard operation, screen-reader behaviour or every accessibility criterion.

### 4.2 Automated scanning and manual accessibility verification

Automated browser-based accessibility scanning, including axe DevTools, provides a separate source of evidence from the pytest regression tests above. Record the pages scanned, browser and tool version, scan date, detected violations and any subsequent remediation. A scan result applies to the pages and states actually inspected; it should not be generalised to untested application states.

Manual verification remains necessary for keyboard-only operation, visible focus behaviour, navigation order, responsive presentation, understandable content and representative screen-reader interactions. Record the actual outcome of these checks against the release candidate being evaluated.

The automated regression tests, browser-based accessibility scans and manual checks are complementary verification activities. None should be presented as a substitute for the others.

## 5. Known coverage gaps and follow-up

The following points were not fully demonstrated by the automated tests inspected for this matrix. They are test-coverage observations, not proof of application defects.

1. **Technician assignment variants:** add direct automated coverage for Administrator assignment and removing an assignment, or retain explicit manual evidence for both.
2. **Status transition matrix:** add parameterised tests for every allowed and disallowed transition for Technicians, Managers and Administrators.
3. **Free-text activity submission:** add a test that posts a `NOTE` through the activity form and verifies the saved user, request, type and details.
4. **Activity ordering:** the request detail view orders activity by descending `recorded_at` and `id` (newest first). Existing display tests verify formatting, not ordering. Confirm the intended display order and add a specific ordering assertion.
5. **All-role request creation:** the core request-creation test uses a Staff account. Confirm equivalent submission access for Technician, Manager and Administrator accounts.
6. **Release-level workflow:** the complete multi-role browser workflow was manually tested using synthetic records on 26 November 2026. All eight acceptance scenarios passed. This provides release-level manual verification alongside the automated component tests, but does not replace automated regression coverage.
7. **Accessibility and deployment:** automated tests do not establish full accessibility conformance or correct production infrastructure configuration. Complete the manual checks in Section 4 for the actual deployment target.

## 6. Explicitly out of scope

The current prototype does not provide the following capabilities. They should not be interpreted as implemented requirements:

- Integration with live property-management, point-of-sale, electronic-lock, CMMS or other hotel/vendor systems.
- Connections to live hotel networks or use of real guest, employee-sensitive or operational records.
- Predictive maintenance, automated fault detection or automated root-cause analysis.
- A dedicated native mobile application.
- Production availability, scalability, disaster-recovery or service-level guarantees.

The repeated-incident dashboard is based on historical support-request counts associated with an asset. It does not predict failures or diagnose their cause.

## 7. Source files

The implementation and tests referenced by this matrix are maintained in the following project areas:

- `accounts/` — authentication, roles, permissions, account security and security maintenance.
- `inventory/` — asset register, asset forms, asset detail views and asset-history visibility.
- `support/` — support request workflows, activity history, management dashboard and error pages.
- `config/` — project settings, URL configuration and shared utilities.
- `docs/USER_GUIDE.md` — current role-specific application workflows.
- `docs/ERD.md` — current application data model and relationships.
- `docs/ARCHITECTURE.md` — current application architecture and request flow.

For a release candidate, run the full automated suite in parallel from the repository root (automatically scaled to available CPU cores):

```powershell
python -m pytest -q -n auto --dist load --reuse-db
```

If running on a machine with limited memory or PostgreSQL connection limits, use the single-process fallback:

```powershell
python -m pytest -q
```

Record the execution result separately, together with the environment and revision tested. This matrix identifies the available verification coverage and the remaining checks; it does not replace the test-run record.
