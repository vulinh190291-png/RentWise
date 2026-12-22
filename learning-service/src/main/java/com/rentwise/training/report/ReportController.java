package com.rentwise.training.report;

import com.rentwise.common.response.ApiResponse;
import com.rentwise.security.CurrentUser;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/me/assessments/{sessionId}/report")
public class ReportController {
    private final ReportService reports;

    ReportController(ReportService reports) { this.reports = reports; }

    @GetMapping
    public ApiResponse<ReportService.View> get(@AuthenticationPrincipal CurrentUser principal,
                                              @PathVariable long sessionId) {
        return ApiResponse.ok(reports.get(principal.id(), sessionId));
    }

    @PostMapping
    public ApiResponse<ReportService.View> save(@AuthenticationPrincipal CurrentUser principal,
                                               @PathVariable long sessionId) {
        return ApiResponse.ok(reports.save(principal.id(), sessionId));
    }
}
